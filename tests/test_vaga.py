from agente.vaga import (
    Vaga,
    classificar_destino,
    deduplicar,
    extrair_id_gupy,
    nome_arquivo,
    normalizar,
)

URL_MCP = "https://finx.gupy.io/job/eyJqb2JJZCI6MTI5MDMzMjYsInNvdXJjZSI6Im1jcF9jYW5kaWRhdGUifQ==?jobBoardSource=mcp_candidate"


def vaga(**kw):
    base = dict(
        fonte="gupy", id_fonte="1", titulo="Analista de Dados Jr", empresa="ACME",
        cidade="São Paulo", modalidade="remote", url="https://acme.gupy.io/jobs/1",
        url_candidatura=None, destino="gupy", descricao="", publicada_em="2026-11-17",
        salario_min=None, salario_max=None,
    )
    base.update(kw)
    return Vaga(**base)


def test_normalizar_caixa_acento_abreviacao():
    assert normalizar("ANALISTA DE DADOS JR") == normalizar("Analista de Dados Júnior") == "analista de dados junior"


def test_extrair_id_gupy():
    assert extrair_id_gupy(URL_MCP) == "12903326"
    assert extrair_id_gupy("https://acme.gupy.io/jobs/12903326?jobBoardSource=linkedin") == "12903326"
    assert extrair_id_gupy("https://example.com/jobs/1") is None


def test_chave_gupy_igual_entre_fontes():
    g = vaga(fonte="gupy", id_fonte="12903326", url=URL_MCP, destino="gupy")
    l = vaga(fonte="linkedin", id_fonte="401", url="https://www.linkedin.com/jobs/view/401",
             url_candidatura="https://finx.gupy.io/jobs/12903326?jobBoardSource=linkedin", destino="gupy")
    assert g.chave() == l.chave() == "gupy:12903326"


def test_chave_texto():
    v = vaga(empresa="ACME S.A.", titulo="Analista de Dados Jr", cidade="São Paulo",
             url="https://x.com/1", destino="desconhecido")
    assert v.chave() == "txt:acme s a|analista de dados junior|sao paulo"


def test_classificar_destino():
    assert classificar_destino("https://acme.gupy.io/jobs/1") == "gupy"
    assert classificar_destino("https://acme.wd1.myworkdayjobs.com/x") == "site_carreira"
    assert classificar_destino("https://boards.greenhouse.io/acme/jobs/1") == "site_carreira"
    assert classificar_destino("https://acme.com.br/carreiras") == "desconhecido"
    assert classificar_destino(None) == "desconhecido"


def test_deduplicar_prefere_gupy_e_respeita_vistas():
    linkedin_1 = vaga(fonte="linkedin", id_fonte="401", url="https://www.linkedin.com/jobs/view/401",
                      url_candidatura="https://acme.gupy.io/jobs/1", destino="gupy")
    gupy_1 = vaga(fonte="gupy", id_fonte="1", url="https://acme.gupy.io/jobs/1")
    txt_b = vaga(fonte="linkedin", id_fonte="7", titulo="Dev Jr", empresa="B", cidade="Taubaté",
                 url="https://www.linkedin.com/jobs/view/7", destino="desconhecido")
    li_9 = vaga(fonte="linkedin", id_fonte="9", titulo="Outra", empresa="C", url="https://www.linkedin.com/jobs/view/9")
    resultado = deduplicar([linkedin_1, gupy_1, txt_b, li_9], vistas={"li:9"})
    assert [v.chave() for v in resultado] == ["gupy:1", txt_b.chave()]
    assert resultado[0].fonte == "gupy"


def test_nome_arquivo_estavel():
    assert nome_arquivo("gupy:1") == nome_arquivo("gupy:1") and len(nome_arquivo("gupy:1")) == 16


def test_ida_e_volta_dict():
    v = vaga(salario_min=2500.0, salario_max=3500.0)
    assert Vaga.de_dict(v.para_dict()) == v
