"""Testes do material por vaga (etapa 3)."""
import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from agente.analise import carregar_analise
from agente.ciclo import pontuar_todas, preparar_material
from agente.config import carregar_perfil, carregar_regras
from agente.material import (ErroMaterial, Material, blocos_do_material, montar_curriculo, projetos_da_base,
                             validar_material)
from agente.vaga import Vaga, nome_arquivo

FIX = Path(__file__).parent / "fixtures"
PERFIL = carregar_perfil(FIX / "perfil.yaml")
ANALISE = carregar_analise(FIX / "analise_valida.json", PERFIL)  # Delta Lake e Azure DevOps: cobertura "nao"

BASE = """# Fulano
**Analista** — Cidade

## Resumo
Resumo antigo.

## Experiência
**Dev — Empresa** · 08/2025 – atual
- Fez coisas.

## Projetos
- **Projeto A** — primeiro.
- **Projeto B** — segundo.
- **Projeto C** — terceiro.

## Certificações e cursos
- Cert nova (10/2026)
- Cert antiga (04/2022)
"""
BASES = {"dados": BASE, "dev": BASE}


def material(**kw) -> dict:
    d = {"base": "dados", "resumo": "Analista com SQL e Excel avançado.", "projetos": ["Projeto C"],
         "apresentacao": "Olá, equipe.\n\nTenho SQL e Excel avançado.\n\nObrigado."}
    d.update(kw)
    return d


def test_projetos_da_base():
    assert projetos_da_base(BASE) == ["Projeto A", "Projeto B", "Projeto C"]


def test_monta_curriculo_troca_resumo_e_reordena_projetos_sem_mexer_no_resto():
    m = validar_material(material(projetos=["Projeto C", "Projeto A"]), BASES, ANALISE)
    cv = montar_curriculo(BASE, m)
    assert "Resumo antigo" not in cv and "Analista com SQL e Excel avançado." in cv
    assert cv.index("Projeto C") < cv.index("Projeto A") < cv.index("Projeto B")
    assert cv.index("Cert nova") < cv.index("Cert antiga")  # datas mantidas, mais recente primeiro
    assert "**Dev — Empresa** · 08/2025 – atual" in cv


@pytest.mark.parametrize("campo,texto", [("resumo", "Tenho experiência com Delta Lake."),
                                         ("apresentacao", "Uso Azure DevOps no dia a dia.")])
def test_recusa_requisito_nao_coberto(campo, texto):
    with pytest.raises(ErroMaterial, match="não cobre"):
        validar_material(material(**{campo: texto}), BASES, ANALISE)


@pytest.mark.parametrize("kw,erro", [({"base": "outra"}, "base"), ({"resumo": ""}, "resumo"),
                                     ({"apresentacao": "x" * 1501}, "apresentacao"),
                                     ({"projetos": ["Inventado"]}, "projetos fora"),
                                     ({"projetos": ["Projeto A", "Projeto A"]}, "repetido")])
def test_recusa_material_malformado(kw, erro):
    with pytest.raises(ErroMaterial, match=erro):
        validar_material(material(**kw), BASES, ANALISE)


def test_blocos_tem_apresentacao_e_curriculo_com_negrito():
    m = Material("dados", "Resumo.", [], "Olá.\n\nObrigado.")
    blocos = blocos_do_material(m, montar_curriculo(BASE, m))
    tipos = [b["type"] for b in blocos]
    assert tipos[:4] == ["heading_2", "paragraph", "paragraph", "divider"]
    proj = next(b for b in blocos if b["type"] == "bulleted_list_item" and "Projeto A" in json.dumps(b))
    rich = proj["bulleted_list_item"]["rich_text"]
    assert [(r["text"]["content"], r["annotations"]["bold"]) for r in rich] == [("Projeto A", True), (" — primeiro.", False)]


def _vaga(i: int) -> Vaga:
    return Vaga(fonte="gupy", id_fonte=str(i), titulo=f"Vaga {i}", empresa="ACME", cidade=None, modalidade="remote",
                url=f"https://acme.gupy.io/jobs/{i}", url_candidatura=None, destino="desconhecido", descricao="",
                publicada_em="2026-11-20", salario_min=None, salario_max=None)


def test_ciclo_seleciona_valida_e_anexa_material(tmp_path):
    # destino desconhecido: decisão "envie_voce"; nota mínima baixa para a análise do fixture entrar.
    regras = replace(carregar_regras(FIX / "regras.yaml"), cidades=[], material_nota_minima=1, material_max=2)
    vagas = [_vaga(1), _vaga(2), _vaga(3)]
    (tmp_path / "novas.json").write_text(json.dumps([{**v.para_dict(), "chave": v.chave()} for v in vagas]),
                                         encoding="utf-8")
    (tmp_path / "analises").mkdir()
    for v in vagas:
        (tmp_path / "analises" / f"{nome_arquivo(v.chave())}.json").write_text(
            (FIX / "analise_valida.json").read_text(encoding="utf-8"), encoding="utf-8")
    contagens = pontuar_todas(tmp_path, PERFIL, regras, date(2026, 11, 21))
    pendentes = json.loads((tmp_path / "material_pendente.json").read_text())
    assert contagens["envie_voce"] == 3 and len(pendentes) == 2  # limitado por material_max

    curriculos = tmp_path / "cv"
    curriculos.mkdir()
    (curriculos / "dados.md").write_text(BASE, encoding="utf-8")
    (tmp_path / "material").mkdir()
    ok, ruim = pendentes
    (tmp_path / "material" / ok["arquivo"]).write_text(json.dumps(material()), encoding="utf-8")
    (tmp_path / "material" / ruim["arquivo"]).write_text(json.dumps(material(resumo="Delta Lake")), encoding="utf-8")

    r = preparar_material(tmp_path, PERFIL, curriculos)
    assert (r["pendentes"], r["prontos"], r["sem_arquivo"]) == (2, 1, [])
    assert len(r["invalidos"]) == 1 and "Delta Lake" in r["invalidos"][0]
    resultados = {x["chave"]: x for x in json.loads((tmp_path / "resultados.json").read_text())}
    assert resultados[ok["chave"]]["filhos"][0]["type"] == "heading_2"
    assert "filhos" not in resultados[ruim["chave"]]
    assert resultados[ok["chave"]]["propriedades"]["Apresentação"].startswith("Olá, equipe.")
    assert "Apresentação" not in resultados[ruim["chave"]]["propriedades"]
    assert (tmp_path / "material" / f"{Path(ok['arquivo']).stem}.md").exists()
    pdf = Path(resultados[ok["chave"]]["pdf"])
    assert pdf.exists() and pdf.name.endswith("_Curriculo_Acme.pdf")


def test_regras_material_padrao_desligado_no_fixture():
    r = carregar_regras(FIX / "regras.yaml")
    assert (r.material_nota_minima, r.material_max) == (75, 0)


def test_pdf_tem_cabecalho_links_e_objetivo():
    from agente.pdf import cabecalho, curriculo_html
    linha = ("**Dev** — Caraguatatuba – SP · (12) 99796-8787 · a@b.com · linkedin.com/in/x · github.com/y · "
             "y.github.io/portfolio")
    c = cabecalho(linha)
    assert (c["cidade"], c["fone"], c["email"]) == ("Caraguatatuba – SP", "(12) 99796-8787", "a@b.com")
    h = curriculo_html("# Fulano\n" + linha + "\n\n## Resumo\nTexto.\n", "Pessoa Programadora Pleno")
    for trecho in ('href="https://linkedin.com/in/x"', 'href="https://github.com/y"',
                   'href="https://y.github.io/portfolio"', "Pessoa Programadora Pleno", "<h2>Resumo</h2>"):
        assert trecho in h


def test_objetivo_longo_recusado():
    with pytest.raises(ErroMaterial, match="objetivo"):
        validar_material(material(objetivo="x" * 61), BASES, ANALISE)


def test_nome_do_pdf_por_empresa_sem_sobrescrever(tmp_path):
    from agente.ciclo import _nome_pdf
    p1 = _nome_pdf(tmp_path, "Kleiton Ferreira", "Sigma Software")
    assert p1.name == "Kleiton_Ferreira_Curriculo_Sigma_Software.pdf"
    p1.write_bytes(b"x")
    assert _nome_pdf(tmp_path, "Kleiton Ferreira", "Sigma Software").name == "Kleiton_Ferreira_Curriculo_Sigma_Software_2.pdf"
    assert _nome_pdf(tmp_path, "Kleiton Ferreira", "Itaú Unibanco S.A.").name == "Kleiton_Ferreira_Curriculo_Itau_Unibanco_S_A.pdf"
