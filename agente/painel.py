"""Linha do banco "Vagas" no Notion, a partir de vaga + análise + nota.

As chaves seguem o formato do conector notion-create-pages: datas viram
"date:<prop>:start" e "date:<prop>:is_datetime" (confirmado no schema da ferramenta).
"""
from __future__ import annotations

from datetime import date

from agente.analise import Analise
from agente.nota import Resultado
from agente.vaga import Vaga

STATUS = {
    "fila_automatica": "Fila automática",
    "envie_voce": "Envie você",
    "descartar": "Descartada",
}


def para_propriedades(
    vaga: Vaga,
    analise: Analise | None,
    resultado: Resultado | None,
    hoje: date,
    erro: str | None = None,
) -> dict:
    p: dict = {
        "Vaga": vaga.titulo,
        "Empresa": vaga.empresa,
        "Fonte": vaga.fonte,
        "ID fonte": vaga.id_alternativo(),
        "Chave": vaga.chave(),
        "Destino": vaga.destino,
        "Link": vaga.url_candidatura or vaga.url,
        "Link da fonte": vaga.url,
        "date:Encontrada:start": hoje.isoformat(),
        "date:Encontrada:is_datetime": 0,
    }
    if vaga.publicada_em:
        p["date:Publicada:start"] = vaga.publicada_em
        p["date:Publicada:is_datetime"] = 0
    if erro is not None:
        p["Status"] = "Erro na análise"
        p["Motivo"] = f"análise inválida: {erro}"
        return p
    if resultado is None:
        raise ValueError("sem resultado e sem erro: nada a gravar")
    if analise is not None:  # vaga barrada no pré-filtro não tem análise
        p["Frente"] = analise.frente
        p["Nível"] = analise.nivel
    p["Nota"] = resultado.nota
    p["Motivo"] = resultado.motivo
    p["Status"] = STATUS[resultado.decisao]
    return p
