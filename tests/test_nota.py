from pathlib import Path

from agente.analise import Analise, Requisito
from agente.config import carregar_regras
from agente.nota import Resultado, pontuar
from agente.vaga import Vaga

REGRAS = carregar_regras(Path(__file__).parent / "fixtures" / "regras.yaml")


def vaga(**kw) -> Vaga:
    base = dict(
        fonte="gupy", id_fonte="12903326", titulo="Analista de Dados Jr", empresa="Finx",
        cidade=None, modalidade=None, url="https://finx.gupy.io/job/x", url_candidatura=None,
        destino="gupy", descricao="", publicada_em="2026-11-17", salario_min=None, salario_max=None,
    )
    base.update(kw)
    return Vaga(**base)


def req(obrig: bool, cob: str, hid: str | None = None) -> Requisito:
    return Requisito(texto="r", obrigatorio=obrig, cobertura=cob, habilidade_id=hid)


def analise(obr=(), des=(), nivel="junior", frente="dados", sinais=(),
            modalidade="remote", cidade=None, smin=None, smax=None) -> Analise:
    return Analise(frente, nivel, list(obr) + list(des), list(sinais), modalidade, cidade, smin, smax)


def completo(**kw) -> Analise:
    obr = [req(True, "sim", "sql")] * 4 + [req(True, "nao")]
    des = [req(False, "sim", "python"), req(False, "nao"), req(False, "nao")]
    return analise(obr=obr, des=des, sinais=["Auxílio Educação"], **kw)


def test_exemplo_completo():
    r = pontuar(vaga(), completo(), REGRAS)
    assert r == Resultado(84, "fila_automatica", "4/5 obrigatórios, 1/3 desejáveis, júnior, dados, +carreira")


def test_parcial_vale_meio():
    a = analise(obr=[req(True, "sim", "sql"), req(True, "parcial", "python")], nivel="pleno", frente="dev")
    r = pontuar(vaga(destino="linkedin_simplificada", fonte="linkedin"), a, REGRAS)
    assert r == Resultado(79, "envie_voce", "1/2 obrigatórios (+1 parcial), sem desejáveis, pleno, dev")


def test_vaga_sem_requisitos():
    r = pontuar(vaga(), analise(nivel="nao_informado", frente="dados"), REGRAS)
    assert (r.nota, r.decisao) == (61, "descartar")
    assert r.motivo == "sem requisitos claros, sem desejáveis, nível não informado, dados"


def test_senior_descarta():
    assert pontuar(vaga(), completo(), REGRAS) and pontuar(vaga(), analise(nivel="senior"), REGRAS) == \
        Resultado(0, "descartar", "nível senior rejeitado")


def test_fora_das_frentes():
    assert pontuar(vaga(), analise(frente="fora"), REGRAS) == Resultado(0, "descartar", "fora das frentes")


def test_salario_abaixo():
    r = pontuar(vaga(salario_max=2500), completo(), REGRAS)
    assert r == Resultado(0, "descartar", "salário até R$ 2500 < mínimo R$ 3000")


def test_salario_nao_informado_nao_descarta():
    r = pontuar(vaga(salario_min=None, salario_max=None), completo(smin=None, smax=None), REGRAS)
    assert r.decisao != "descartar"


def test_presencial_outra_cidade():
    r = pontuar(vaga(), analise(modalidade="on-site", cidade="Ribeirão Preto"), REGRAS)
    assert r == Resultado(0, "descartar", "presencial/híbrido fora das cidades aceitas")


def test_remoto_qualquer_cidade():
    r = pontuar(vaga(), analise(modalidade="remote", cidade="Ribeirão Preto"), REGRAS)
    assert r.decisao != "descartar"


def test_cidade_com_acento_casa():
    r = pontuar(vaga(cidade="SAO PAULO"), analise(modalidade="on-site"), REGRAS)
    assert r.decisao != "descartar"


def test_bonus_carreira_limitado():
    obr = [req(True, "sim", "sql")] * 4 + [req(True, "nao")]
    des = [req(False, "sim", "python"), req(False, "nao"), req(False, "nao")]
    a = analise(obr=obr, des=des, sinais=["a", "b", "c"])
    assert pontuar(vaga(), a, REGRAS).nota == 89


def test_outra_tech_e_trainee():
    a = analise(obr=[req(True, "sim", "sql")], nivel="trainee", frente="outra_tech")
    assert pontuar(vaga(), a, REGRAS).nota == 79


def test_destino_desconhecido_vai_para_voce():
    r = pontuar(vaga(destino="desconhecido"), completo(), REGRAS)
    assert r.decisao == "envie_voce"
