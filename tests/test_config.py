from pathlib import Path

import pytest

from agente.config import ErroConfig, carregar_perfil, carregar_regras

FIX = Path(__file__).parent / "fixtures"


def _escrever(tmp_path: Path, nome: str, texto: str) -> Path:
    f = tmp_path / nome
    f.write_text(texto, encoding="utf-8")
    return f


def test_carrega_exemplos():
    p = carregar_perfil(FIX / "perfil.yaml")
    r = carregar_regras(FIX / "regras.yaml")
    assert p.habilidade("sql").nome == "SQL"
    assert "power_bi" in p.ids()
    assert r.corte == 65 and r.pesos.obrigatorios == 55 and r.salario_minimo == 3000


def test_rejeita_habilidade_sem_evidencia(tmp_path):
    f = _escrever(tmp_path, "perfil.yaml",
                  "habilidades:\n  - id: sql\n    nome: SQL\n    nivel: basico\n    evidencia: ''\n")
    with pytest.raises(ErroConfig, match="evidencia"):
        carregar_perfil(f)


def test_rejeita_ids_duplicados(tmp_path):
    f = _escrever(tmp_path, "perfil.yaml",
                  "habilidades:\n"
                  "  - {id: sql, nome: SQL, nivel: basico, evidencia: x}\n"
                  "  - {id: sql, nome: SQL2, nivel: basico, evidencia: y}\n")
    with pytest.raises(ErroConfig, match="duplicad"):
        carregar_perfil(f)


def test_rejeita_nivel_invalido(tmp_path):
    f = _escrever(tmp_path, "perfil.yaml",
                  "habilidades:\n  - {id: sql, nome: SQL, nivel: expert, evidencia: x}\n")
    with pytest.raises(ErroConfig, match="nivel"):
        carregar_perfil(f)


def test_pesos_principais_somam_100(tmp_path):
    f = _escrever(tmp_path, "regras.yaml",
                  "termos_busca: {}\npesos: {obrigatorios: 50, desejaveis: 15, nivel: 15, frente: 15}\n")
    with pytest.raises(ErroConfig, match="100"):
        carregar_regras(f)


def test_padroes_quando_ausentes(tmp_path):
    f = _escrever(tmp_path, "regras.yaml", "termos_busca:\n  dados: [analista de dados]\n")
    r = carregar_regras(f)
    assert r.corte == 65 and r.max_analises_por_ciclo == 40 and r.envios_por_ciclo == 5
    assert r.pesos.obrigatorios == 55 and r.pesos.bonus_carreira_max == 10
    assert r.linkedin_local == "Brasil" and r.max_dias_publicacao == 7


def test_aceita_habilidade_sem_nivel(tmp_path):
    f = _escrever(tmp_path, "perfil.yaml", "habilidades:\n  - {id: sql, nome: SQL, evidencia: x}\n")
    assert carregar_perfil(f).habilidade("sql").nivel is None


def test_salario_com_excecao(tmp_path):
    f = _escrever(tmp_path, "regras.yaml",
                  "termos_busca: {}\nsalario_minimo: 4500\nsalario_minimo_excecao: 3000\n"
                  "nota_minima_excecao_salario: 80\n")
    r = carregar_regras(f)
    assert (r.salario_minimo, r.salario_minimo_excecao, r.nota_minima_excecao_salario) == (4500, 3000, 80)


def test_salario_excecao_padrao_desligada(tmp_path):
    r = carregar_regras(_escrever(tmp_path, "regras.yaml", "termos_busca: {}\n"))
    assert r.salario_minimo_excecao is None and r.nota_minima_excecao_salario == 80


def test_rejeita_excecao_maior_que_minimo(tmp_path):
    f = _escrever(tmp_path, "regras.yaml", "termos_busca: {}\nsalario_minimo: 3000\nsalario_minimo_excecao: 4500\n")
    with pytest.raises(ErroConfig, match="excecao"):
        carregar_regras(f)


def test_nota_maxima_central_parcial_padrao(tmp_path):
    r = carregar_regras(_escrever(tmp_path, "regras.yaml", "termos_busca: {}\n"))
    assert r.nota_maxima_central_parcial == 80
