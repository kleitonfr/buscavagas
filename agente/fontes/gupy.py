"""Busca na Gupy e converte os itens do search_jobs em Vaga.

A busca chama direto o servidor MCP público de candidatos da Gupy (sem login), para que os dados
das vagas vão para o arquivo sem passar pelo Claude (que os redigitava e chegou a inventar links).
"""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from agente.config import Regras
from agente.vaga import Vaga, normalizar

URL_MCP = "https://candidates.mcp.api.gupy.io/mcp"
LIMITE_POR_BUSCA = 5

# careerPageName genérico: a empresa real é o subdomínio de jobUrl.
NOMES_GENERICOS = {"oportunidades", "carreiras", "vagas", "trabalhe conosco", "careers", "jobs"}


def de_gupy(item: dict) -> Vaga:
    job_url = item.get("jobUrl") or ""
    career = item.get("careerPageName") or ""
    empresa = career
    if normalizar(career) in NOMES_GENERICOS:
        host = (urlparse(job_url).hostname or "").split(".")[0]
        empresa = host or career
    if item.get("isConfidentialCareerPage"):
        empresa = "Confidencial"
    salario = item.get("salary") or {}
    # Só salário mensal e extraído com confiança: "R$ 110/hora" ou valores de confiança baixa viram None.
    if (salario.get("status") in ("disclosed", "range")
            and salario.get("period") in (None, "monthly")
            and salario.get("confidence") != "low"):
        salario_min, salario_max = salario.get("min"), salario.get("max")
    else:
        salario_min, salario_max = None, None
    publicada = (item.get("publishedDate") or "")[:10] or None
    return Vaga(
        fonte="gupy",
        id_fonte=str(item["id"]),
        titulo=item.get("name") or "",
        empresa=empresa,
        cidade=item.get("city") or None,
        modalidade=item.get("workplaceType") or None,
        url=job_url,
        url_candidatura=job_url,
        destino="gupy",
        descricao=item.get("description") or "",
        publicada_em=publicada,
        salario_min=float(salario_min) if salario_min is not None else None,
        salario_max=float(salario_max) if salario_max is not None else None,
    )


def carregar_gupy(caminho: Path) -> list[Vaga]:
    """Arquivo = lista JSON de itens (concatenação de data.data de cada search_jobs)."""
    itens = json.loads(Path(caminho).read_text(encoding="utf-8"))
    return [de_gupy(i) for i in itens]


def ler_resposta(texto: str) -> list[dict]:
    """Extrai a lista de vagas da resposta (SSE) de uma chamada search_jobs."""
    # split("\n") e não splitlines(): descrições podem ter U+2028, que splitlines() quebraria.
    linhas = [linha[5:].strip() for linha in texto.split("\n") if linha.startswith("data:")]
    if not linhas:
        raise ValueError(f"resposta inesperada da Gupy: {texto[:80]!r}")
    mensagem = json.loads(linhas[-1])
    if "error" in mensagem:
        raise ValueError(f"erro da Gupy: {mensagem['error'].get('message')}")
    resultado = mensagem["result"]
    conteudo = resultado["content"][0]["text"]
    if resultado.get("isError"):
        raise ValueError(f"erro da Gupy: {conteudo[:120]}")
    return json.loads(conteudo)["data"]["data"]


def _enviar(corpo: dict, sessao: str | None) -> tuple[str, str | None]:
    cabecalhos = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                  "User-Agent": "buscavagas-client/1.0"}
    if sessao:
        cabecalhos["Mcp-Session-Id"] = sessao
    req = urllib.request.Request(URL_MCP, json.dumps(corpo).encode("utf-8"), cabecalhos)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace"), r.headers.get("Mcp-Session-Id") or sessao


def abrir_sessao() -> Callable[[dict], list[dict]]:
    """Faz o handshake MCP e devolve a função que chama search_jobs."""
    _, sessao = _enviar({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-06-18", "capabilities": {},
        "clientInfo": {"name": "buscavagas-client", "version": "1.0"}}}, None)
    _enviar({"jsonrpc": "2.0", "method": "notifications/initialized"}, sessao)

    def chamar(argumentos: dict) -> list[dict]:
        time.sleep(0.5)
        texto, _ = _enviar({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                            "params": {"name": "search_jobs", "arguments": argumentos}}, sessao)
        return ler_resposta(texto)

    return chamar


def buscar(regras: Regras, vistas: set[str],
           chamar: Callable[[dict], list[dict]] | None = None) -> tuple[list[dict], list[str]]:
    """Devolve (itens, falhas): uma busca por termo e por empresa-alvo, sem repetir id.

    Na primeira falha para e mantém o já coletado.
    """
    base = {"sortBy": "publishedDate", "limit": LIMITE_POR_BUSCA,
            "jobTypes": ",".join(regras.gupy_tipos), "workplaceTypes": ",".join(regras.modalidades)}
    ids_vistos = sorted(v[5:] for v in vistas if v.startswith("gupy:") and v[5:].isdigit())
    if ids_vistos:
        base["excludeIds"] = ",".join(ids_vistos)
    termos = dict.fromkeys(t for lista in regras.termos_busca.values() for t in lista)
    consultas = [{"term": t} for t in termos] + [{"careerPageName": e} for e in regras.empresas_alvo]
    itens: dict = {}
    try:
        if chamar is None:
            chamar = abrir_sessao()
        for consulta in consultas:
            for item in chamar({**base, **consulta}):
                itens.setdefault(item["id"], item)
    except Exception as e:
        return list(itens.values()), [f"gupy ({type(e).__name__}: {str(e)[:100]})"]
    return list(itens.values()), []
