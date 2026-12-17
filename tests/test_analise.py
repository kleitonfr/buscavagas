import json
from pathlib import Path

import pytest

from agente.analise import ErroAnalise, carregar_analise, validar_analise
from agente.config import carregar_perfil

FIX = Path(__file__).parent / "fixtures"
PERFIL = carregar_perfil(FIX / "perfil.yaml")


def _valida() -> dict:
    return json.loads((FIX / "analise_valida.json").read_text(encoding="utf-8"))


def test_analise_valida():
    a = carregar_analise(FIX / "analise_valida.json", PERFIL)
    assert a.frente == "dados" and len(a.requisitos) == 5


def test_rejeita_habilidade_inexistente():
    d = _valida()
    d["requisitos"][0]["habilidade_id"] = "kubernetes"
    with pytest.raises(ErroAnalise, match="kubernetes"):
        validar_analise(d, PERFIL)


def test_rejeita_cobertura_sem_habilidade():
    d = _valida()
    d["requisitos"][3]["habilidade_id"] = None  # cobertura "parcial" exige habilidade
    with pytest.raises(ErroAnalise):
        validar_analise(d, PERFIL)


def test_rejeita_frente_invalida():
    d = _valida()
    d["frente"] = "marketing"
    with pytest.raises(ErroAnalise):
        validar_analise(d, PERFIL)


def test_rejeita_nivel_invalido():
    d = _valida()
    d["nivel"] = "senior2"
    with pytest.raises(ErroAnalise):
        validar_analise(d, PERFIL)


def test_json_quebrado(tmp_path):
    f = tmp_path / "analise.json"
    f.write_text("{nao é json", encoding="utf-8")
    with pytest.raises(ErroAnalise):
        carregar_analise(f, PERFIL)


def test_central_e_opcional_e_padrao_falso():
    a = validar_analise(_valida(), PERFIL)
    assert all(r.central is False for r in a.requisitos)
    d = _valida()
    d["requisitos"][2]["central"] = True
    assert validar_analise(d, PERFIL).requisitos[2].central is True


def test_central_so_em_obrigatorio():
    d = _valida()
    d["requisitos"][4]["central"] = True  # Azure DevOps é desejável
    with pytest.raises(ErroAnalise, match="central"):
        validar_analise(d, PERFIL)


def test_salario_invalido_vira_erro_de_analise():
    for valor in ["R$ 3.000", "3.000,00", [1], True]:
        d = _valida()
        d["salario_max"] = valor
        with pytest.raises(ErroAnalise, match="salario"):
            validar_analise(d, PERFIL)


def test_afirmativa_padrao_e_valores():
    dados = _valida()
    assert validar_analise(dados, PERFIL).afirmativa == "nao"
    dados.pop("afirmativa")
    assert validar_analise(dados, PERFIL).afirmativa == "nao"  # análises antigas continuam válidas
    dados["afirmativa"] = "outro_grupo"
    assert validar_analise(dados, PERFIL).afirmativa == "outro_grupo"
    dados["afirmativa"] = "talvez"
    with pytest.raises(ErroAnalise):
        validar_analise(dados, PERFIL)


def test_requisito_experiencia_opcional():
    dados = _valida()
    dados["requisitos"][2]["experiencia"] = True
    a = validar_analise(dados, PERFIL)
    assert a.requisitos[2].experiencia is True and a.requisitos[0].experiencia is False
