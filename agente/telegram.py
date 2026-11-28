"""Resumo do ciclo e envio pelo bot do Telegram (token e chat_id só por variável de ambiente).

CLI de configuração:
  python -m agente.telegram chat-id   descobre o chat_id (depois de você mandar "oi" ao bot)
  python -m agente.telegram teste     envia uma mensagem de teste
"""
from __future__ import annotations

import json
import os
import sys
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


def montar_falha(texto: str, quando: datetime) -> str:
    return f"⚠️ Busca de vagas — {quando:%d/%m %H:%M}\nCiclo interrompido: {texto}"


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


def descobrir_chat_id(token: str, abrir: Callable = urllib.request.urlopen) -> str | None:
    """chat_id da mensagem mais recente recebida pelo bot (getUpdates guarda ~24 h)."""
    with abrir(f"https://api.telegram.org/bot{token}/getUpdates", timeout=20) as r:
        dados = json.load(r)
    for update in reversed(dados.get("result") or []):
        chat = (update.get("message") or {}).get("chat") or {}
        if "id" in chat:
            return str(chat["id"])
    return None


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    comando = argv[0] if argv else ""
    if comando == "chat-id":
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        if not token:
            print("TELEGRAM_BOT_TOKEN não está definido. Rode: setx TELEGRAM_BOT_TOKEN \"SEU_TOKEN\" "
                  "e abra um PowerShell novo.")
            return 1
        try:
            chat_id = descobrir_chat_id(token)
        except OSError as e:
            print(f"Não consegui falar com o Telegram ({e}). Confira se o token foi copiado inteiro.")
            return 1
        if chat_id is None:
            print("Nenhuma mensagem encontrada. Abra o seu bot no Telegram, toque em Iniciar, mande \"oi\" "
                  "e rode este comando de novo.")
            return 1
        print(f"Seu chat_id: {chat_id}")
        print(f"Agora rode: setx TELEGRAM_CHAT_ID \"{chat_id}\"")
        return 0
    if comando == "falha":
        from zoneinfo import ZoneInfo
        quando = datetime.now(ZoneInfo("America/Sao_Paulo"))
        ok = enviar_do_ambiente(montar_falha(" ".join(argv[1:]) or "motivo não informado", quando))
        print("Aviso de falha enviado." if ok else "Não enviou (veja o aviso acima).")
        return 0 if ok else 1
    if comando == "teste":
        ok = enviar_do_ambiente("✅ Teste do agente de busca de vagas: o bot está funcionando.")
        print("Mensagem enviada. Confira o Telegram." if ok else "Não enviou (veja o aviso acima).")
        return 0 if ok else 1
    print("uso: python -m agente.telegram chat-id | teste | falha <motivo>")
    return 2


if __name__ == "__main__":
    sys.exit(main())
