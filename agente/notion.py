"""Banco "Vagas" no Notion pela API oficial: ler as vistas e criar as linhas, sem o agente copiar nada.

O token vem da variável NOTION_TOKEN (integração interna conectada ao banco) e vai só no cabeçalho.
As propriedades chegam no formato plano de agente/painel.py e são convertidas aqui para o formato da API.
"""
from __future__ import annotations

import json
import time
import uuid
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path
from typing import Callable

API = "https://api.notion.com/v1"
VERSAO = "2025-09-03"  # versão com data sources (o id em config/regras.yaml é de data source)
TENTATIVAS = 4
PAUSA_ENTRE_CRIACOES = 0.35  # limite da API: ~3 pedidos por segundo

TITULO = {"Vaga"}
TEXTO = {"Empresa", "ID fonte", "Chave", "Motivo", "Apresentação"}
ARQUIVO = {"Currículo"}  # valor: {"id": <file upload>, "name": <nome do arquivo>}
SELECAO = {"Fonte", "Destino", "Status", "Frente", "Nível"}
URL = {"Link", "Link da fonte"}
NUMERO = {"Nota"}


class ErroNotion(RuntimeError):
    """Falha ao falar com o Notion (token, rede, permissão ou dado recusado)."""


def _texto(valor: str) -> list[dict]:
    return [{"type": "text", "text": {"content": str(valor)[:2000]}}]


def para_api(props: dict) -> dict:
    """Converte as propriedades planas (formato do painel) para o formato da API do Notion."""
    saida: dict = {}
    for chave, valor in props.items():
        if chave.startswith("date:"):
            _, nome, campo = chave.split(":", 2)
            if campo == "start" and valor:
                saida[nome] = {"date": {"start": valor}}
            continue
        if valor is None:
            continue
        if chave in TITULO:
            saida[chave] = {"title": _texto(valor)}
        elif chave in TEXTO:
            saida[chave] = {"rich_text": _texto(valor)}
        elif chave in SELECAO:
            saida[chave] = {"select": {"name": str(valor)}}
        elif chave in URL:
            saida[chave] = {"url": valor}
        elif chave in NUMERO:
            saida[chave] = {"number": valor}
        elif chave in ARQUIVO:
            saida[chave] = {"files": [{"type": "file_upload", "file_upload": {"id": valor["id"]},
                                       "name": valor["name"]}]}
        else:
            raise ErroNotion(f"propriedade sem tipo conhecido: {chave}")
    return saida


def _texto_de(prop: dict | None) -> str:
    if not prop:
        return ""
    partes = prop.get("rich_text") or prop.get("title") or []
    return "".join(p.get("plain_text") or p.get("text", {}).get("content", "") for p in partes)


class Cliente:
    def __init__(self, token: str, abrir: Callable = urllib.request.urlopen, dormir: Callable = time.sleep):
        if not token:
            raise ErroNotion("NOTION_TOKEN ausente")
        self._token = token
        self._abrir = abrir
        self._dormir = dormir

    def chamar(self, metodo: str, caminho: str, corpo: dict | None = None) -> dict:
        dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
        for tentativa in range(1, TENTATIVAS + 1):
            pedido = urllib.request.Request(f"{API}{caminho}", data=dados, method=metodo, headers={
                "Authorization": f"Bearer {self._token}", "Notion-Version": VERSAO,
                "Content-Type": "application/json"})
            try:
                with self._abrir(pedido, timeout=30) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                # 429 (limite) e 5xx: espera e tenta de novo. Outros códigos: erro do pedido, não adianta repetir.
                if (e.code == 429 or e.code >= 500) and tentativa < TENTATIVAS:
                    espera = e.headers.get("Retry-After") if e.headers else None
                    self._dormir(float(espera) if espera else 2.0 * tentativa)
                    continue
                try:
                    detalhe = json.loads(e.read().decode("utf-8")).get("message", "")
                except Exception:
                    detalhe = ""
                raise ErroNotion(f"HTTP {e.code} {detalhe[:150]}".strip()) from None
            except (urllib.error.URLError, TimeoutError) as e:
                if tentativa < TENTATIVAS:
                    self._dormir(2.0 * tentativa)
                    continue
                raise ErroNotion(f"{type(e).__name__}: {str(e)[:100]}") from None
        raise ErroNotion("sem resposta")  # não chega aqui

    def ler_vistas(self, data_source_id: str, desde: date) -> tuple[list[str], int]:
        """Chave e ID fonte das linhas com Encontrada >= desde. Devolve (valores únicos, linhas lidas)."""
        if not data_source_id:
            raise ErroNotion("notion.data_source_id ausente em config/regras.yaml")
        valores: dict[str, None] = {}
        linhas = 0
        corpo: dict = {"page_size": 100, "filter": {"property": "Encontrada",
                                                    "date": {"on_or_after": desde.isoformat()}}}
        while True:
            r = self.chamar("POST", f"/data_sources/{data_source_id}/query", corpo)
            for pagina in r.get("results", []):
                linhas += 1
                props = pagina.get("properties", {})
                for nome in ("Chave", "ID fonte"):
                    v = _texto_de(props.get(nome))
                    if v:
                        valores[v] = None
            if not r.get("has_more"):
                return list(valores), linhas
            corpo = {**corpo, "start_cursor": r["next_cursor"]}

    def enviar_arquivo(self, caminho: Path, tipo: str = "application/pdf") -> str:
        """Sobe um arquivo pequeno (até 20 MB) pela File Upload API e devolve o id para usar num bloco."""
        caminho = Path(caminho)
        r = self.chamar("POST", "/file_uploads", {"filename": caminho.name, "content_type": tipo})
        limite = "----buscavagas" + uuid.uuid4().hex
        corpo = (f"--{limite}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{caminho.name}\"\r\n"
                 f"Content-Type: {tipo}\r\n\r\n").encode() + caminho.read_bytes() + f"\r\n--{limite}--\r\n".encode()
        pedido = urllib.request.Request(f"{API}/file_uploads/{r['id']}/send", data=corpo, method="POST", headers={
            "Authorization": f"Bearer {self._token}", "Notion-Version": VERSAO,
            "Content-Type": f"multipart/form-data; boundary={limite}"})
        try:
            with self._abrir(pedido, timeout=60) as resp:
                enviado = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise ErroNotion(f"upload HTTP {e.code}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            raise ErroNotion(f"upload {type(e).__name__}") from None
        if enviado.get("status") != "uploaded":
            raise ErroNotion(f"upload com status {enviado.get('status')!r}")
        return r["id"]

    def descartar_antigas(self, data_source_id: str, antes_de: date, motivo: str) -> int:
        """Marca "Descartada" as linhas abertas, não enviadas, com Encontrada < antes_de. Devolve quantas."""
        filtro = {"and": [
            {"property": "Encontrada", "date": {"before": antes_de.isoformat()}},
            {"property": "Enviada", "checkbox": {"equals": False}},
            {"or": [{"property": "Status", "select": {"equals": s}} for s in ("Envie você", "Fila automática")]}]}
        ids, corpo = [], {"page_size": 100, "filter": filtro}
        while True:
            r = self.chamar("POST", f"/data_sources/{data_source_id}/query", corpo)
            ids += [p["id"] for p in r.get("results", [])]
            if not r.get("has_more"):
                break
            corpo = {**corpo, "start_cursor": r["next_cursor"]}
        for n, pid in enumerate(ids):
            if n:
                self._dormir(PAUSA_ENTRE_CRIACOES)
            self.chamar("PATCH", f"/pages/{pid}", {"properties": para_api({"Status": "Descartada", "Motivo": motivo})})
        return len(ids)

    def criar_linha(self, data_source_id: str, props: dict, filhos: list[dict] | None = None) -> str:
        corpo = {"parent": {"type": "data_source_id", "data_source_id": data_source_id},
                 "properties": para_api(props)}
        if filhos:
            corpo["children"] = filhos
        r = self.chamar("POST", "/pages", corpo)
        return r.get("id", "")

    def criar_linhas(self, data_source_id: str, resultados: list[dict], ja_gravadas: set[str],
                     ao_gravar: Callable[[str], None]) -> tuple[int, list[str]]:
        """Cria uma linha por resultado ainda não gravado. Devolve (criadas, erros). Para no primeiro erro."""
        if not data_source_id:
            raise ErroNotion("notion.data_source_id ausente em config/regras.yaml")
        criadas = 0
        for item in resultados:
            chave = item["chave"]
            if chave in ja_gravadas:
                continue
            if criadas:
                self._dormir(PAUSA_ENTRE_CRIACOES)
            try:
                self.criar_linha(data_source_id, item["propriedades"], item.get("filhos"))
            except ErroNotion as e:
                return criadas, [f"{chave}: {e}"]
            ja_gravadas.add(chave)
            ao_gravar(chave)
            criadas += 1
        return criadas, []
