from datetime import datetime

from agente import telegram
from agente.telegram import enviar, enviar_do_ambiente, montar_resumo


def test_montar_resumo():
    c = {"novas": 37, "fila_automatica": 8, "envie_voce": 3, "descartadas": 25, "erros": 1, "adiadas": 0}
    assert montar_resumo(c, datetime(2026, 11, 21, 8, 0), ["linkedin"]) == (
        "🔎 Busca de vagas — 21/11 08:00\n"
        "Novas analisadas: 37\n"
        "✅ Fila automática: 8\n"
        "✋ Envie você: 3\n"
        "🗑️ Descartadas: 25\n"
        "⚠️ Erros de análise: 1\n"
        "Fontes com falha: linkedin")


def test_montar_resumo_sem_falhas_com_adiadas():
    c = {"novas": 37, "fila_automatica": 8, "envie_voce": 3, "descartadas": 25, "erros": 1, "adiadas": 5}
    texto = montar_resumo(c, datetime(2026, 11, 21, 8, 0), [])
    assert "⏭️ Para o próximo ciclo: 5" in texto
    assert "Fontes com falha" not in texto
    assert texto.endswith("⚠️ Erros de análise: 1\n⏭️ Para o próximo ciclo: 5")


def test_enviar_monta_requisicao():
    capturadas = []

    def abrir(req, timeout=None):
        capturadas.append(req)

    enviar("olá", token="TOKEN", chat_id="123", abrir=abrir)
    req = capturadas[0]
    assert req.full_url.endswith("/botTOKEN/sendMessage")
    corpo = req.data.decode("utf-8")
    assert "chat_id=123" in corpo and "text=" in corpo


def test_sem_variaveis_nao_quebra(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    assert enviar_do_ambiente("oi") is False
