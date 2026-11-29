"""Testes da fonte LinkedIn.

Fixtures: linkedin_lista.html e linkedin_detalhe_simplificada.html são capturas reais (2026-11-21).
linkedin_detalhe_externa.html é SINTÉTICO (cópia da simplificada + bloco code#applyUrl), porque
nenhum detalhe real com candidatura externa apareceu nas capturas (429 frequente). Recapturar quando possível.
"""
import urllib.error
from pathlib import Path

from agente.fontes.linkedin import buscar, parse_detalhe, parse_lista

FIX = Path(__file__).parent / "fixtures"


def ler(nome: str) -> str:
    return (FIX / nome).read_text(encoding="utf-8")


def test_parse_lista():
    itens = parse_lista(ler("linkedin_lista.html"))
    assert len(itens) >= 5
    assert all(i["id"].isdigit() and i["titulo"] and i["empresa"] for i in itens)


def test_parse_detalhe_simplificada():
    d = parse_detalhe(ler("linkedin_detalhe_simplificada.html"))
    assert d["simplificada"] is True and d["url_candidatura"] is None and len(d["descricao"]) > 100


def test_parse_detalhe_externa():
    d = parse_detalhe(ler("linkedin_detalhe_externa.html"))
    assert d["simplificada"] is False
    assert d["url_candidatura"].startswith("http") and "linkedin.com" not in d["url_candidatura"]


def test_buscar_monta_vagas_e_pula_vistas():
    lista = ler("linkedin_lista.html")
    externa = ler("linkedin_detalhe_externa.html")
    primeiro_id = parse_lista(lista)[0]["id"]
    chamadas = []

    def obter(url):
        chamadas.append(url)
        return lista if "seeMoreJobPostings" in url else externa

    vagas, falhas = buscar(["analista de dados"], "Brasil", {f"li:{primeiro_id}"}, obter=obter, pausa=0)
    assert falhas == []
    assert not any(url.endswith("/jobPosting/" + primeiro_id) for url in chamadas)
    assert all(v.fonte == "linkedin" and v.descricao for v in vagas)
    assert primeiro_id not in {v.id_fonte for v in vagas}
    assert len(vagas) == len(parse_lista(lista)) - 1


def test_buscar_falha_http():
    def falha(url):
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)

    vagas, falhas = buscar(["x"], "Brasil", set(), obter=falha, pausa=0)
    assert vagas == []
    assert falhas == ["linkedin (HTTP 429 na busca, 0 vagas coletadas)"]


def test_buscar_diz_motivo_quando_falha_no_detalhe_e_mantem_coletadas():
    lista = ler("linkedin_lista.html")
    externa = ler("linkedin_detalhe_externa.html")
    detalhes = []

    def obter(url):
        if "seeMoreJobPostings" in url:
            return lista
        detalhes.append(url)
        return externa if len(detalhes) == 1 else "   "

    vagas, falhas = buscar(["x"], "Brasil", set(), obter=obter, pausa=0)
    assert len(vagas) == 1
    assert falhas == ["linkedin (resposta vazia no detalhe, 1 vagas coletadas)"]
