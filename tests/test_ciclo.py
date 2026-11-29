import json
import shutil
from dataclasses import replace
from datetime import date
from pathlib import Path

from agente.config import carregar_perfil, carregar_regras
from agente.ciclo import pontuar_todas, preparar
from agente.vaga import Vaga, nome_arquivo

FIX = Path(__file__).parent / "fixtures"
HOJE = date(2026, 11, 21)
# Sem restrição de cidade aqui: a vaga 12903326 do fixture é presencial em Ribeirão Preto e cairia
# no pré-filtro; os testes de preparar abaixo tratam de deduplicação, datas, vistas e limite.
REGRAS = replace(carregar_regras(FIX / "regras.yaml"), cidades=[])
PERFIL = carregar_perfil(FIX / "perfil.yaml")


def sem_linkedin(termos, local, vistas, max_detalhes=40):
    return [], []


def linkedin_com(vagas):
    def buscar(termos, local, vistas, max_detalhes=40):
        return [v for v in vagas if v.chave() not in vistas], []
    return buscar


def falha_linkedin(termos, local, vistas, max_detalhes=40):
    return [], ["linkedin"]


def preparar_com_gupy(trabalho: Path) -> None:
    (trabalho / "brutos").mkdir(parents=True, exist_ok=True)
    shutil.copy(FIX / "gupy_busca.json", trabalho / "brutos" / "gupy.json")


def ler_novas(trabalho: Path) -> list[dict]:
    return json.loads((trabalho / "novas.json").read_text(encoding="utf-8"))


def vaga_linkedin(id_fonte: str, publicada: str, url_cand: str | None = None, titulo="Dev Jr") -> Vaga:
    return Vaga(
        fonte="linkedin", id_fonte=id_fonte, titulo=titulo, empresa="Outra", cidade="São Paulo",
        modalidade="remote", url=f"https://www.linkedin.com/jobs/view/{id_fonte}", url_candidatura=url_cand,
        destino="gupy" if url_cand else "linkedin_simplificada", descricao="x", publicada_em=publicada,
        salario_min=None, salario_max=None,
    )


def test_preparar_remove_duplicada_entre_fontes(tmp_path):
    preparar_com_gupy(tmp_path)
    dup = vaga_linkedin("401", "2026-11-17", url_cand="https://finx.gupy.io/jobs/12903326")
    preparar(tmp_path, REGRAS, HOJE, buscar_linkedin=linkedin_com([dup]))
    chaves = [n["chave"] for n in ler_novas(tmp_path)]
    assert chaves.count("gupy:12903326") == 1
    assert "li:401" not in chaves and all(not c.startswith("li:") for c in chaves)


def test_preparar_filtra_gupy_antiga(tmp_path):
    preparar_com_gupy(tmp_path)
    preparar(tmp_path, REGRAS, HOJE, buscar_linkedin=sem_linkedin)
    ids = [n["id_fonte"] for n in ler_novas(tmp_path)]
    assert "12903326" in ids and "12848395" not in ids


def test_preparar_respeita_vistas(tmp_path):
    preparar_com_gupy(tmp_path)
    (tmp_path / "vistas.json").write_text(json.dumps(["gupy:12903326"]), encoding="utf-8")
    preparar(tmp_path, REGRAS, HOJE, buscar_linkedin=sem_linkedin)
    assert all(n["chave"] != "gupy:12903326" for n in ler_novas(tmp_path))


def test_preparar_limita_e_adia(tmp_path):
    preparar_com_gupy(tmp_path)
    recente = vaga_linkedin("900", "2026-11-20")
    regras = replace(REGRAS, max_analises_por_ciclo=1)
    r = preparar(tmp_path, regras, HOJE, buscar_linkedin=linkedin_com([recente]))
    novas = ler_novas(tmp_path)
    assert r["novas"] == 1 and r["adiadas"] == 1
    assert novas[0]["id_fonte"] == "900"  # mais recente primeiro
    falhas = json.loads((tmp_path / "falhas.json").read_text(encoding="utf-8"))
    assert falhas["adiadas"] == 1


def test_preparar_continua_sem_linkedin(tmp_path):
    preparar_com_gupy(tmp_path)
    r = preparar(tmp_path, REGRAS, HOJE, buscar_linkedin=falha_linkedin)
    assert r["falhas"] == ["linkedin"]
    assert any(n["fonte"] == "gupy" for n in ler_novas(tmp_path))


def test_preparar_sem_arquivo_busca_gupy_e_grava_bruto(tmp_path):
    item = json.loads((FIX / "gupy_busca.json").read_text(encoding="utf-8"))[0]
    recebidas = []

    def gupy_ok(regras, vistas):
        recebidas.append(vistas)
        return [item], []

    (tmp_path / "vistas.json").write_text(json.dumps(["gupy:1"]), encoding="utf-8")
    r = preparar(tmp_path, REGRAS, HOJE, buscar_linkedin=sem_linkedin, buscar_gupy=gupy_ok)
    assert recebidas == [{"gupy:1"}] and r["falhas"] == []
    assert [n["id_fonte"] for n in ler_novas(tmp_path)] == ["12903326"]
    bruto = json.loads((tmp_path / "brutos" / "gupy.json").read_text(encoding="utf-8"))
    assert bruto == [item]


def test_preparar_registra_falha_da_gupy(tmp_path):
    r = preparar(tmp_path, REGRAS, HOJE, buscar_linkedin=sem_linkedin,
                 buscar_gupy=lambda regras, vistas: ([], ["gupy (OSError: bloqueado)"]))
    assert r["falhas"] == ["gupy (OSError: bloqueado)"]
    # Sem resultado nenhum não grava o bruto: rodar de novo busca outra vez.
    assert not (tmp_path / "brutos" / "gupy.json").exists()


def _vaga_gupy(i: int) -> Vaga:
    return Vaga(
        fonte="gupy", id_fonte=str(i), titulo=f"Vaga {i}", empresa="ACME", cidade=None, modalidade=None,
        url=f"https://acme.gupy.io/jobs/{i}", url_candidatura=None, destino="gupy", descricao="",
        publicada_em="2026-11-20", salario_min=None, salario_max=None,
    )


def test_pontuar_todas_marca_erros(tmp_path):
    vagas = [_vaga_gupy(1), _vaga_gupy(2), _vaga_gupy(3)]
    (tmp_path / "novas.json").write_text(
        json.dumps([{**v.para_dict(), "chave": v.chave()} for v in vagas], ensure_ascii=False),
        encoding="utf-8",
    )
    (tmp_path / "analises").mkdir()
    valida = (FIX / "analise_valida.json").read_text(encoding="utf-8")
    (tmp_path / "analises" / f"{nome_arquivo(vagas[0].chave())}.json").write_text(valida, encoding="utf-8")
    # vagas[1]: análise ausente
    invalida = json.loads(valida)
    invalida["requisitos"][0]["habilidade_id"] = "kubernetes"
    (tmp_path / "analises" / f"{nome_arquivo(vagas[2].chave())}.json").write_text(
        json.dumps(invalida), encoding="utf-8")

    contagens = pontuar_todas(tmp_path, PERFIL, REGRAS, HOJE)
    # Análise inválida vira erro; análise ausente é adiada (sem linha no painel, volta no próximo ciclo).
    assert contagens["erros"] == 1 and contagens["adiadas"] == 1
    resultados = json.loads((tmp_path / "resultados.json").read_text(encoding="utf-8"))
    assert len(resultados) == 2
    assert sum(1 for r in resultados if r["propriedades"]["Status"] == "Erro na análise") == 1
    assert vagas[1].chave() not in {r["chave"] for r in resultados}


def test_cli_imprime_emoji_em_console_cp1252(tmp_path, monkeypatch):
    # O console do Windows pode usar cp1252; o resumo tem emoji e não pode quebrar.
    import io
    from agente.ciclo import main
    fake = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")
    monkeypatch.setattr("sys.stdout", fake)
    assert main(["resumo", "--trabalho", str(tmp_path), "--config", str(FIX)]) == 0


def test_preparar_pre_filtra_e_registra(tmp_path):
    preparar_com_gupy(tmp_path)
    senior = vaga_linkedin("777", "2026-11-20", titulo="Desenvolvedor PHP Sênior")
    r = preparar(tmp_path, REGRAS, HOJE, buscar_linkedin=linkedin_com([senior]))
    assert r["pre_descartadas"] == 1
    assert all(n["id_fonte"] != "777" for n in ler_novas(tmp_path))
    pre = json.loads((tmp_path / "pre_descartadas.json").read_text(encoding="utf-8"))
    assert pre[0]["id_fonte"] == "777" and pre[0]["motivo"] == "nível senior no título"


def test_pontuar_todas_inclui_pre_descartadas(tmp_path):
    preparar_com_gupy(tmp_path)
    senior = vaga_linkedin("777", "2026-11-20", titulo="Desenvolvedor PHP Sênior")
    preparar(tmp_path, REGRAS, HOJE, buscar_linkedin=linkedin_com([senior]))
    contagens = pontuar_todas(tmp_path, PERFIL, REGRAS, HOJE)
    resultados = json.loads((tmp_path / "resultados.json").read_text(encoding="utf-8"))
    pre = [r for r in resultados if r["propriedades"]["Motivo"].startswith("pré-filtro:")]
    assert len(pre) == 1 and pre[0]["propriedades"]["Status"] == "Descartada"
    assert contagens["pre_descartadas"] == 1 and contagens["descartadas"] >= 1


def test_pontuar_todas_sobrevive_a_erro_inesperado(tmp_path):
    v = _vaga_gupy(1)
    (tmp_path / "novas.json").write_text(json.dumps([{**v.para_dict(), "chave": v.chave()}]), encoding="utf-8")
    (tmp_path / "analises").mkdir()
    ruim = json.loads((FIX / "analise_valida.json").read_text(encoding="utf-8"))
    ruim.update(modalidade="hybrid", cidade=123)  # cidade numérica quebra a comparação de cidades
    (tmp_path / "analises" / f"{nome_arquivo(v.chave())}.json").write_text(json.dumps(ruim), encoding="utf-8")
    regras = replace(REGRAS, cidades=["São Paulo"])  # com cidades, a comparação de cidade roda
    contagens = pontuar_todas(tmp_path, PERFIL, regras, HOJE)
    assert contagens["erros"] == 1
    resultados = json.loads((tmp_path / "resultados.json").read_text(encoding="utf-8"))
    assert resultados[0]["propriedades"]["Status"] == "Erro na análise"


def test_preparar_informa_arquivo_e_vistas(tmp_path):
    preparar_com_gupy(tmp_path)
    (tmp_path / "vistas.json").write_text(json.dumps(["gupy:1", "li:2"]), encoding="utf-8")
    r = preparar(tmp_path, REGRAS, HOJE, buscar_linkedin=sem_linkedin)
    assert r["vistas"] == 2
    for n in ler_novas(tmp_path):
        assert n["arquivo"] == nome_arquivo(n["chave"]) + ".json"
