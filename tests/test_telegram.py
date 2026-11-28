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


def test_descobrir_chat_id():
    import io
    import json
    from agente.telegram import descobrir_chat_id
    resposta = {"ok": True, "result": [
        {"update_id": 1, "message": {"chat": {"id": 111}, "text": "antigo"}},
        {"update_id": 2, "message": {"chat": {"id": 987654321}, "text": "oi"}},
    ]}
    urls = []

    def abrir(url, timeout=None):
        urls.append(url)
        return io.BytesIO(json.dumps(resposta).encode("utf-8"))

    assert descobrir_chat_id("TOKEN", abrir=abrir) == "987654321"
    assert urls[0].endswith("/botTOKEN/getUpdates")


def test_descobrir_chat_id_sem_mensagens():
    import io
    from agente.telegram import descobrir_chat_id
    assert descobrir_chat_id("T", abrir=lambda url, timeout=None: io.BytesIO(b'{"ok": true, "result": []}')) is None


def test_cli_chat_id_sem_token(monkeypatch, capsys):
    from agente.telegram import main
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert main(["chat-id"]) == 1
    assert "TELEGRAM_BOT_TOKEN" in capsys.readouterr().out


def test_montar_falha():
    from agente.telegram import montar_falha
    assert montar_falha("passo 7: Notion indisponível", datetime(2026, 11, 21, 8, 0)) == (
        "⚠️ Busca de vagas — 21/11 08:00\nCiclo interrompido: passo 7: Notion indisponível")


def test_cli_falha_sem_token_nao_quebra(monkeypatch):
    from agente.telegram import main
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert main(["falha", "passo 3"]) == 1
