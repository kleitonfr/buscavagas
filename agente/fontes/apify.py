"""LinkedIn via Apify (actor cheap_scraper/linkedin-job-scraper), sem login nem cookies.

Roda só no ciclo da manhã, para caber no plano grátis. Dois tetos de custo por execução:
maxItems (vagas) e maxTotalChargeUsd (dólares). O token vem da variável APIFY_TOKEN e vai só no cabeçalho.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Callable, Mapping

from agente.config import Regras
from agente.fontes import linkedin
from agente.vaga import Vaga, classificar_destino, normalizar

URL = "https://api.apify.com/v2/acts/cheap_scraper~linkedin-job-scraper/run-sync-get-dataset-items"
ESPERA_SEGUNDOS = 240  # a chamada síncrona do Apify aceita no máximo 300 s
HORA_LIMITE = 12  # só ciclos antes do meio-dia usam o Apify


def de_apify(item: dict) -> Vaga:
    id_vaga = str(item["jobId"])
    partes = [p.strip() for p in (item.get("location") or "").split(",") if p.strip()]
    cidade = partes[0] if partes else None
    if normalizar(cidade) in ("brasil", "brazil"):
        cidade = None
    externa = item.get("applyUrl") or ""
    host = (urllib.parse.urlparse(externa).hostname or "").lower()
    if host == "linkedin.com" or host.endswith(".linkedin.com"):
        externa = ""  # o actor às vezes devolve o próprio link da vaga: não é o site da empresa
    if item.get("applyType") == "EASY_APPLY":
        destino, url_candidatura = "linkedin_simplificada", None
    else:
        destino, url_candidatura = classificar_destino(externa or None), externa or None
    return Vaga(
        fonte="linkedin",
        id_fonte=id_vaga,
        titulo=item.get("jobTitle") or "",
        empresa=item.get("companyName") or "",
        cidade=cidade,
        modalidade=linkedin._modalidade(item.get("location") or ""),
        url=f"{linkedin.BASE}/jobs/view/{id_vaga}",
        url_candidatura=url_candidatura,
        destino=destino,
        descricao=item.get("jobDescription") or "",
        publicada_em=(item.get("publishedAt") or "")[:10] or None,
        # salaryInfo vem como texto livre em formato não conferido: não vira número.
        salario_min=None,
        salario_max=None,
    )


def _motivo(erro: Exception) -> str:
    if isinstance(erro, urllib.error.HTTPError):
        try:
            detalhe = json.loads(erro.read().decode("utf-8"))["error"]["message"]
        except Exception:
            detalhe = ""
        return f"HTTP {erro.code} {detalhe[:100]}".strip()
    return f"{type(erro).__name__}: {str(erro)[:80]}"


def url_busca(termo: str, local: str, horas: int) -> str:
    """URL de busca do LinkedIn com janela em horas (o actor só aceita 24 h, 7 ou 30 dias em publishedAt)."""
    return f"{linkedin.BASE}/jobs/search/?" + urllib.parse.urlencode(
        {"keywords": termo, "location": local, "f_TPR": f"r{horas * 3600}", "sortBy": "DD"})


def buscar(termos: list[str], local: str, vistas: set[str], *, token: str, max_itens: int, max_usd: float,
           horas: int = 24, abrir: Callable = urllib.request.urlopen) -> tuple[list[Vaga], list[str]]:
    """Uma execução do actor com todos os termos: vagas publicadas nas últimas `horas` horas."""
    parametros = urllib.parse.urlencode({"timeout": ESPERA_SEGUNDOS, "maxTotalChargeUsd": max_usd})
    if horas == 24:
        entrada = {"keyword": termos, "locations": [local], "publishedAt": "r86400",
                   "maxItems": max_itens, "saveOnlyUniqueItems": True}
    else:  # janela fora das opções do actor: URLs de busca do próprio LinkedIn (testado em 17/12)
        entrada = {"startUrls": [{"url": url_busca(t, local, horas)} for t in termos],
                   "maxItems": max_itens, "saveOnlyUniqueItems": True}
    pedido = urllib.request.Request(
        f"{URL}?{parametros}", json.dumps(entrada).encode("utf-8"),
        {"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    try:
        with abrir(pedido, timeout=ESPERA_SEGUNDOS + 40) as r:
            itens = json.loads(r.read().decode("utf-8"))
        vagas: dict[str, Vaga] = {}
        for item in itens:
            if not item.get("jobId") or f"li:{item['jobId']}" in vistas:
                continue
            vagas.setdefault(str(item["jobId"]), de_apify(item))
    except Exception as e:
        return [], [f"linkedin (apify: {_motivo(e)})"]
    if not itens:
        return [], ["linkedin (apify: 0 resultados)"]
    return list(vagas.values()), []


def escolher(regras: Regras, agora: datetime, ambiente: Mapping[str, str]) -> Callable:
    """Devolve a função de busca do LinkedIn deste ciclo (mesma assinatura de linkedin.buscar)."""
    if regras.apify_max_itens <= 0:
        return linkedin.buscar
    token = ambiente.get("APIFY_TOKEN")

    def buscar_do_ciclo(termos, local, vistas, max_detalhes=40):
        if not token:
            vagas, falhas = linkedin.buscar(termos, local, vistas, max_detalhes=max_detalhes)
            return vagas, ["linkedin (apify: APIFY_TOKEN ausente)"] + falhas
        if agora.hour >= HORA_LIMITE:
            return [], []
        # Segunda-feira: a rotina não roda no fim de semana, então olha 72 h para pegar sábado e domingo.
        horas = 72 if agora.weekday() == 0 else 24
        return buscar(termos, regras.apify_local, vistas, token=token,
                      max_itens=regras.apify_max_itens, max_usd=regras.apify_max_usd, horas=horas)

    return buscar_do_ciclo
