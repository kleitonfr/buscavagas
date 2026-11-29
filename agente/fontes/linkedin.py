"""Busca pública do LinkedIn (endpoints jobs-guest, sem login e sem cookies).

Seletores validados contra linkedin_lista.html e linkedin_detalhe_simplificada.html (capturas reais).
Candidatura externa: code#applyUrl com a URL num comentário HTML (o `url=` de redirecionamento
do LinkedIn é decodificado). A ausência desse bloco é tratada como candidatura simplificada.
"""
from __future__ import annotations

import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

from bs4 import BeautifulSoup, Comment

from agente.vaga import Vaga, classificar_destino, normalizar

BASE = "https://www.linkedin.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def url_busca(termo: str, local: str, horas: int = 24, inicio: int = 0) -> str:
    q = urllib.parse.urlencode(
        {"keywords": termo, "location": local, "f_TPR": f"r{horas * 3600}", "start": inicio},
        quote_via=urllib.parse.quote,
    )
    return f"{BASE}/jobs-guest/jobs/api/seeMoreJobPostings/search?{q}"


def url_detalhe(id_vaga: str) -> str:
    return f"{BASE}/jobs-guest/jobs/api/jobPosting/{id_vaga}"


def obter_html(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        if r.status != 200:
            raise urllib.error.HTTPError(url, r.status, "resposta inesperada", r.headers, None)
        return r.read().decode("utf-8", "replace")


def _texto(el) -> str:
    return el.get_text(" ", strip=True) if el is not None else ""


def parse_lista(html: str) -> list[dict]:
    s = BeautifulSoup(html, "html.parser")
    itens = []
    for card in s.select("div.base-card"):
        m = re.search(r"urn:li:jobPosting:(\d+)", card.get("data-entity-urn") or "")
        if not m:
            continue
        id_vaga = m.group(1)
        tempo = card.select_one("time[datetime]")
        itens.append({
            "id": id_vaga,
            "titulo": _texto(card.select_one("h3.base-search-card__title")),
            "empresa": _texto(card.select_one("h4.base-search-card__subtitle")),
            "local": _texto(card.select_one("span.job-search-card__location")),
            "url": f"{BASE}/jobs/view/{id_vaga}",
            "publicada_em": tempo.get("datetime")[:10] if tempo and tempo.get("datetime") else None,
        })
    return itens


def _url_externa(code) -> str | None:
    comentario = next((c for c in code.contents if isinstance(c, Comment)), None)
    bruto = str(comentario) if comentario is not None else code.get_text()
    m = re.search(r"https?://[^\s\"']+", bruto)
    if not m:
        return None
    url = m.group(0)
    partes = urllib.parse.urlparse(url)
    if "linkedin.com" in partes.netloc and "/redir" in partes.path:
        destino = urllib.parse.parse_qs(partes.query).get("url")
        if destino:
            return destino[0]
    return url


def parse_detalhe(html: str) -> dict:
    s = BeautifulSoup(html, "html.parser")
    desc = s.select_one("div.show-more-less-html__markup")
    code = s.find("code", id="applyUrl")
    url_cand = _url_externa(code) if code is not None else None
    return {
        "descricao": desc.get_text("\n", strip=True) if desc is not None else "",
        "simplificada": url_cand is None,
        "url_candidatura": url_cand,
    }


def _obter_valido(url: str, obter: Callable[[str], str]) -> str:
    html = obter(url)
    if not html or not html.strip():
        raise ValueError(f"resposta vazia de {url}")
    return html


def _falha(erro: Exception, etapa: str, coletadas: int) -> str:
    if isinstance(erro, urllib.error.HTTPError):
        motivo = f"HTTP {erro.code}"
    elif isinstance(erro, ValueError) and str(erro).startswith("resposta vazia"):
        motivo = "resposta vazia"
    else:
        motivo = f"{type(erro).__name__}: {str(erro)[:80]}"
    return f"linkedin ({motivo} {etapa}, {coletadas} vagas coletadas)"


def _modalidade(local: str) -> str | None:
    n = normalizar(local)
    if "remoto" in n or "remote" in n:
        return "remote"
    if "hibrido" in n or "hybrid" in n:
        return "hybrid"
    return None


def buscar(
    termos: list[str],
    local: str,
    vistas: set[str],
    obter: Callable[[str], str] = obter_html,
    pausa: float = 2.0,
    max_detalhes: int = 40,
) -> tuple[list[Vaga], list[str]]:
    """Devolve (vagas, falhas). Na primeira falha de HTTP/resposta, para e mantém o já coletado.

    Vagas já vistas são puladas (sem chamada de detalhe). Vagas sem detalhe não entram.
    """
    vagas: list[Vaga] = []
    primeira = True
    detalhes = 0
    for termo in termos:
        try:
            if not primeira:
                time.sleep(pausa)
            primeira = False
            cartoes = parse_lista(_obter_valido(url_busca(termo, local), obter))
        except Exception as e:
            return vagas, [_falha(e, "na busca", len(vagas))]
        for c in cartoes:
            if f"li:{c['id']}" in vistas:
                continue
            if detalhes >= max_detalhes:
                return vagas, []
            try:
                time.sleep(pausa)
                det = parse_detalhe(_obter_valido(url_detalhe(c["id"]), obter))
            except Exception as e:
                return vagas, [_falha(e, "no detalhe", len(vagas))]
            detalhes += 1
            if det["simplificada"]:
                destino = "linkedin_simplificada"
            else:
                destino = classificar_destino(det["url_candidatura"])
            vagas.append(Vaga(
                fonte="linkedin",
                id_fonte=c["id"],
                titulo=c["titulo"],
                empresa=c["empresa"],
                cidade=c["local"].split(",")[0].strip() or None,
                modalidade=_modalidade(c["local"]),
                url=c["url"],
                url_candidatura=det["url_candidatura"],
                destino=destino,
                descricao=det["descricao"],
                publicada_em=c["publicada_em"],
                salario_min=None,
                salario_max=None,
            ))
    return vagas, []
