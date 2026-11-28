from datetime import date

from agente.analise import Analise
from agente.nota import Resultado
from agente.painel import para_propriedades
from agente.vaga import Vaga


def vaga_gupy() -> Vaga:
    return Vaga(
        fonte="gupy", id_fonte="12903326", titulo="Analista de Dados Jr", empresa="Finx",
        cidade="Ribeirão Preto", modalidade="remote", url="https://finx.gupy.io/job/x",
        url_candidatura="https://finx.gupy.io/jobs/12903326", destino="gupy", descricao="",
        publicada_em="2026-11-17", salario_min=None, salario_max=None,
    )


def analise() -> Analise:
    return Analise("dados", "junior", [], [], "remote", None, None, None)


def test_propriedades_vaga_pontuada():
    p = para_propriedades(vaga_gupy(), analise(), Resultado(84, "fila_automatica", "4/5 ..."), date(2026, 11, 21))
    assert p["Vaga"] == "Analista de Dados Jr" and p["Status"] == "Fila automática" and p["Nota"] == 84
    assert p["Chave"] == "gupy:12903326" and p["ID fonte"] == "gupy:12903326"
    assert p["date:Encontrada:start"] == "2026-11-21"


def test_propriedades_erro():
    p = para_propriedades(vaga_gupy(), None, None, date(2026, 11, 21), erro="habilidade 'kubernetes' não existe")
    assert p["Status"] == "Erro na análise" and "Nota" not in p
    assert p["Motivo"] == "análise inválida: habilidade 'kubernetes' não existe"


def test_propriedades_sem_analise_pre_filtro():
    p = para_propriedades(vaga_gupy(), None, Resultado(0, "descartar", "pré-filtro: nível senior no título"),
                          date(2026, 11, 21))
    assert p["Status"] == "Descartada" and p["Motivo"] == "pré-filtro: nível senior no título"
    assert "Frente" not in p and "Nível" not in p and p["Nota"] == 0


def test_propriedades_tem_data_de_publicacao():
    p = para_propriedades(vaga_gupy(), analise(), Resultado(84, "fila_automatica", "x"), date(2026, 11, 21))
    assert p["date:Publicada:start"] == "2026-11-17" and p["date:Publicada:is_datetime"] == 0
