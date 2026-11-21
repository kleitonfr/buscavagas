"""Resumo do ciclo e envio pelo bot do Telegram (token e chat_id só por variável de ambiente)."""
from __future__ import annotations

import os
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Callable


def montar_resumo(contagens: dict[str, int], quando: datetime, falhas: list[str]) -> str:
    linhas = [
        f"🔎 Busca de vagas — {quando:%d/%m %H:%M}",
        f"Novas analisadas: {contagens.get('novas', 0)}",
        f"✅ Fila automática: {contagens.get('fila_automatica', 0)}",
        f"✋ Envie você: {contagens.get('envie_voce', 0)}",
        f"🗑️ Descartadas: {contagens.get('descartadas', 0)}",
        f"⚠️ Erros de análise: {contagens.get('erros', 0)}",
    ]
    if contagens.get("adiadas", 0):
        linhas.append(f"⏭️ Para o próximo ciclo: {contagens['adiadas']}")
    if falhas:
        linhas.append("Fontes com falha: " + ", ".join(falhas))
    return "\n".join(linhas)


def enviar(texto: str, token: str, chat_id: str, abrir: Callable = urllib.request.urlopen) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    corpo = urllib.parse.urlencode({"chat_id": chat_id, "text": texto}).encode("utf-8")
    abrir(urllib.request.Request(url, data=corpo), timeout=20)


def enviar_do_ambiente(texto: str) -> bool:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("aviso: TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID ausentes; resumo não enviado")
        return False
    try:
        enviar(texto, token, chat_id)
    except OSError as e:
        print(f"aviso: falha ao enviar pelo Telegram: {e}")
        return False
    return True
