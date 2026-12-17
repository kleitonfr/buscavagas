"""Testes da fonte LinkedIn via Apify (cheap_scraper/linkedin-job-scraper).

Os itens seguem o exemplo de saída da documentação do actor; não são uma captura real.
"""
import io
import json
import urllib.error
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from agente.config import carregar_regras
from agente.fontes import apify, linkedin

FIX = Path(__file__).parent / "fixtures"


def item(**extra) -> dict:
    base = {
        "jobId": "4354494117", "jobTitle": "Desenvolvedor PHP Júnior", "companyName": "ACME",
        "location": "São Paulo, São Paulo, Brazil", "publishedAt": "2026-11-28T00:00:00.000Z",
        "jobUrl": "https://br.linkedin.com/jobs/view/dev-php-4354494117?trk=x",
        "jobDescription": "PHP e Laravel", "salaryInfo": [],
        "applyUrl": "https://br.linkedin.com/jobs/view/dev-php-4354494117?trk=x", "applyType": "EXTERNAL",
    }
    return {**base, **extra}


def test_converte_item():
    v = apify.de_apify(item())
    assert (v.fonte, v.id_fonte, v.titulo, v.empresa) == ("linkedin", "4354494117", "Desenvolvedor PHP Júnior", "ACME")
    assert (v.cidade, v.modalidade, v.publicada_em, v.descricao) == ("São Paulo", None, "2026-11-28", "PHP e Laravel")
    assert v.url == "https://www.linkedin.com/jobs/view/4354494117"
    assert (v.salario_min, v.salario_max) == (None, None)


def test_externa_com_link_do_proprio_linkedin_fica_desconhecida():
    v = apify.de_apify(item())
    assert v.url_candidatura is None and v.destino == "desconhecido"


def test_externa_para_gupy_e_candidatura_simplificada():
    g = apify.de_apify(item(applyUrl="https://acme.gupy.io/jobs/123"))
    assert (g.destino, g.url_candidatura, g.chave()) == ("gupy", "https://acme.gupy.io/jobs/123", "gupy:123")
    s = apify.de_apify(item(applyType="EASY_APPLY", location="Brazil"))
    assert (s.destino, s.url_candidatura, s.cidade) == ("linkedin_simplificada", None, None)


def test_buscar_envia_limites_token_no_cabecalho_e_pula_vistas():
    pedidos = []

    def abrir(req, timeout):
        pedidos.append(req)
        itens = [item(), item(jobId="2"), item(jobId="2"), {"error": "sem id"}]
        return io.BytesIO(json.dumps(itens).encode("utf-8"))

    vagas, falhas = apify.buscar(["PHP", "Laravel"], "Brazil", {"li:4354494117"}, token="segredo",
                                 max_itens=50, max_usd=0.1, abrir=abrir)
    assert falhas == [] and [v.id_fonte for v in vagas] == ["2"]
    req = pedidos[0]
    assert "cheap_scraper~linkedin-job-scraper/run-sync-get-dataset-items" in req.full_url
    assert "maxTotalChargeUsd=0.1" in req.full_url and "segredo" not in req.full_url
    assert req.get_header("Authorization") == "Bearer segredo"
    assert json.loads(req.data) == {"keyword": ["PHP", "Laravel"], "locations": ["Brazil"],
                                    "publishedAt": "r86400", "maxItems": 50, "saveOnlyUniqueItems": True}


def test_buscar_erro_diz_motivo_sem_vazar_token():
    def abrir(req, timeout):
        corpo = io.BytesIO(json.dumps({"error": {"message": "limite mensal atingido"}}).encode())
        raise urllib.error.HTTPError(req.full_url, 402, "Payment Required", {}, corpo)

    vagas, falhas = apify.buscar(["PHP"], "Brazil", set(), token="segredo", max_itens=5, max_usd=0.1, abrir=abrir)
    assert vagas == [] and falhas == ["linkedin (apify: HTTP 402 limite mensal atingido)"]


def test_buscar_sem_resultado_avisa():
    vagas, falhas = apify.buscar(["PHP"], "Brazil", set(), token="t", max_itens=5, max_usd=0.1,
                                 abrir=lambda req, timeout: io.BytesIO(b"[]"))
    assert vagas == [] and falhas == ["linkedin (apify: 0 resultados)"]


def _regras(**extra):
    return replace(carregar_regras(FIX / "regras.yaml"), **extra)


def test_escolher_sem_apify_configurado_usa_busca_publica():
    assert apify.escolher(_regras(apify_max_itens=0), datetime(2026, 11, 30, 8), {}) is linkedin.buscar


def test_escolher_usa_apify_so_de_manha(monkeypatch):
    chamadas = []
    monkeypatch.setattr(apify, "buscar", lambda *a, **k: chamadas.append((a, k)) or ([], []))
    regras = _regras(apify_max_itens=50, apify_max_usd=0.1, apify_local="Brazil")
    ambiente = {"APIFY_TOKEN": "t"}
    apify.escolher(regras, datetime(2026, 11, 30, 8, 5), ambiente)(["PHP"], "Brasil", set(), max_detalhes=40)
    # 30/11/2026 é segunda-feira: janela de 72 h; terça volta a 24 h.
    assert chamadas == [((["PHP"], "Brazil", set()), {"token": "t", "max_itens": 50, "max_usd": 0.1, "horas": 72})]
    apify.escolher(regras, datetime(2026, 12, 1, 8, 5), ambiente)(["PHP"], "Brasil", set(), max_detalhes=40)
    assert chamadas[1][1]["horas"] == 24
    chamadas.pop()
    tarde = apify.escolher(regras, datetime(2026, 11, 30, 13, 10), ambiente)
    assert tarde(["PHP"], "Brasil", set(), max_detalhes=40) == ([], []) and len(chamadas) == 1


def test_escolher_sem_token_avisa_e_tenta_busca_publica(monkeypatch):
    monkeypatch.setattr(linkedin, "buscar", lambda *a, **k: ([], ["linkedin (HTTP 429)"]))
    buscar = apify.escolher(_regras(apify_max_itens=50), datetime(2026, 11, 30, 8), {})
    assert buscar(["PHP"], "Brasil", set(), max_detalhes=40) == (
        [], ["linkedin (apify: APIFY_TOKEN ausente)", "linkedin (HTTP 429)"])


def test_config_le_secao_apify(tmp_path):
    texto = (FIX / "regras.yaml").read_text(encoding="utf-8")
    arquivo = tmp_path / "regras.yaml"
    arquivo.write_text(texto + "\napify:\n  max_itens: 50\n  max_usd: 0.1\n  local: Brazil\n", encoding="utf-8")
    r = carregar_regras(arquivo)
    assert (r.apify_max_itens, r.apify_max_usd, r.apify_local) == (50, 0.1, "Brazil")
    assert carregar_regras(FIX / "regras.yaml").apify_max_itens == 0


def test_cli_preparar_usa_a_fonte_escolhida(monkeypatch, tmp_path):
    from agente import ciclo
    marcador = object()
    recebido = {}
    monkeypatch.setattr(apify, "escolher", lambda regras, agora, ambiente: marcador)
    monkeypatch.setattr(ciclo, "preparar", lambda *a, **k: recebido.update(k) or {})
    monkeypatch.setattr(ciclo, "Cliente", lambda *a, **k: None)  # sem chamar o Notion de verdade
    monkeypatch.setattr(ciclo, "ler_vistas", lambda *a, **k: 0)
    assert ciclo.main(["preparar", "--trabalho", str(tmp_path), "--config", str(FIX)]) == 0
    assert recebido == {"buscar_linkedin": marcador}


def test_buscar_72h_usa_urls_de_busca_do_linkedin():
    pedidos = []

    def abrir(req, timeout):
        pedidos.append(req)
        return io.BytesIO(json.dumps([item()]).encode("utf-8"))

    vagas, falhas = apify.buscar(["analista de dados", "PHP"], "Brazil", set(), token="t", max_itens=50,
                                 max_usd=0.1, horas=72, abrir=abrir)
    assert falhas == [] and len(vagas) == 1
    entrada = json.loads(pedidos[0].data)
    assert set(entrada) == {"startUrls", "maxItems", "saveOnlyUniqueItems"} and entrada["maxItems"] == 50
    urls = [u["url"] for u in entrada["startUrls"]]
    assert urls[0] == ("https://www.linkedin.com/jobs/search/?keywords=analista+de+dados&location=Brazil"
                       "&f_TPR=r259200&sortBy=DD")
    assert "keywords=PHP" in urls[1]
