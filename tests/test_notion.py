"""Testes do banco "Vagas" pela API do Notion (respostas falsas; nenhuma chamada real)."""
import io
import json
import urllib.error
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from agente.ciclo import gravar, ler_vistas
from agente.config import carregar_regras
from agente.notion import Cliente, ErroNotion, para_api

FIX = Path(__file__).parent / "fixtures"
REGRAS = replace(carregar_regras(FIX / "regras.yaml"), notion_data_source_id="ds-1", max_dias_publicacao=30)

PROPS = {
    "Vaga": "Analista de Dados Jr", "Empresa": "Finx", "Fonte": "gupy", "ID fonte": "gupy:1", "Chave": "gupy:1",
    "Destino": "gupy", "Link": "https://finx.gupy.io/job/x", "Link da fonte": "https://finx.gupy.io/job/x",
    "date:Encontrada:start": "2026-12-01", "date:Encontrada:is_datetime": 0,
    "date:Publicada:start": "2026-11-30", "date:Publicada:is_datetime": 0,
    "Frente": "dados", "Nível": "junior", "Nota": 84, "Motivo": "4/5 obrigatórios", "Status": "Fila automática",
}


class Resposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def erro_http(codigo: int, corpo: dict | None = None, retry_after: str | None = None):
    cab = {"Retry-After": retry_after} if retry_after else {}
    return urllib.error.HTTPError("u", codigo, "x", cab, io.BytesIO(json.dumps(corpo or {}).encode()))


class Falso:
    """Abre pedidos devolvendo as respostas da fila, em ordem; guarda os pedidos feitos."""

    def __init__(self, *respostas):
        self.respostas = list(respostas)
        self.pedidos = []

    def __call__(self, pedido, timeout=None):
        self.pedidos.append(pedido)
        r = self.respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return Resposta(json.dumps(r).encode())

    def corpo(self, i: int) -> dict:
        return json.loads(self.pedidos[i].data.decode())


def pagina(chave: str, id_fonte: str) -> dict:
    def rt(v):
        return {"type": "rich_text", "rich_text": [{"plain_text": v, "text": {"content": v}}]}
    return {"properties": {"Chave": rt(chave), "ID fonte": rt(id_fonte)}}


def cliente(falso: Falso) -> Cliente:
    return Cliente("tok", abrir=falso, dormir=lambda s: None)


def test_para_api_converte_cada_tipo():
    api = para_api(PROPS)
    assert api["Vaga"] == {"title": [{"type": "text", "text": {"content": "Analista de Dados Jr"}}]}
    assert api["Empresa"]["rich_text"][0]["text"]["content"] == "Finx"
    assert api["Status"] == {"select": {"name": "Fila automática"}}
    assert api["Link"] == {"url": "https://finx.gupy.io/job/x"}
    assert api["Nota"] == {"number": 84}
    assert api["Encontrada"] == {"date": {"start": "2026-12-01"}}
    assert api["Publicada"] == {"date": {"start": "2026-11-30"}}
    assert not any(k.startswith("date:") for k in api)


def test_para_api_recusa_propriedade_desconhecida():
    with pytest.raises(ErroNotion):
        para_api({"Inventada": "x"})


def test_ler_vistas_pagina_filtra_por_data_e_grava(tmp_path):
    f = Falso({"results": [pagina("gupy:1", "gupy:1"), pagina("txt:a|b|c", "li:9")], "has_more": True,
               "next_cursor": "c2"},
              {"results": [pagina("gupy:2", "gupy:2")], "has_more": False})
    linhas = ler_vistas(tmp_path, REGRAS, date(2026, 12, 1), cliente(f))
    assert linhas == 3
    assert json.loads((tmp_path / "vistas.json").read_text()) == ["gupy:1", "txt:a|b|c", "li:9", "gupy:2"]
    assert f.pedidos[0].full_url.endswith("/data_sources/ds-1/query")
    assert f.corpo(0)["filter"] == {"property": "Encontrada", "date": {"on_or_after": "2026-11-01"}}
    assert "start_cursor" not in f.corpo(0) and f.corpo(1)["start_cursor"] == "c2"
    assert f.pedidos[0].get_header("Authorization") == "Bearer tok"
    assert f.pedidos[0].get_header("Notion-version") == "2025-09-03"


def test_sem_token_e_erro():
    with pytest.raises(ErroNotion, match="NOTION_TOKEN"):
        Cliente("")


def test_repete_em_429_e_para_em_400():
    f = Falso(erro_http(429, retry_after="1"), {"results": [], "has_more": False})
    assert cliente(f).ler_vistas("ds-1", date(2026, 11, 1)) == ([], 0)
    f = Falso(erro_http(400, {"message": "Encontrada is not a property"}))
    with pytest.raises(ErroNotion, match="HTTP 400 Encontrada is not a property"):
        cliente(f).ler_vistas("ds-1", date(2026, 11, 1))
    assert len(f.pedidos) == 1


def _resultados(tmp_path, chaves):
    itens = [{"chave": c, "propriedades": {**PROPS, "Chave": c}} for c in chaves]
    (tmp_path / "resultados.json").write_text(json.dumps(itens), encoding="utf-8")


def test_gravar_cria_linhas_no_data_source(tmp_path):
    _resultados(tmp_path, ["gupy:1", "gupy:2"])
    f = Falso({"id": "p1"}, {"id": "p2"})
    r = gravar(tmp_path, REGRAS, cliente(f))
    assert r == {"resultados": 2, "criadas": 2, "ja_gravadas": 0, "faltam": 0, "erros": [], "avisos": [], "antigas_descartadas": 0}
    assert f.corpo(0)["parent"] == {"type": "data_source_id", "data_source_id": "ds-1"}
    assert f.corpo(1)["properties"]["Chave"]["rich_text"][0]["text"]["content"] == "gupy:2"
    assert json.loads((tmp_path / "gravadas.json").read_text()) == ["gupy:1", "gupy:2"]


def test_gravar_de_novo_nao_duplica_e_continua_de_onde_parou(tmp_path):
    _resultados(tmp_path, ["gupy:1", "gupy:2", "gupy:3"])
    f = Falso({"id": "p1"}, erro_http(400, {"message": "validation"}))
    r = gravar(tmp_path, REGRAS, cliente(f))
    assert (r["criadas"], r["faltam"]) == (1, 2) and r["erros"] == ["gupy:2: HTTP 400 validation"]
    f = Falso({"id": "p2"}, {"id": "p3"})
    r = gravar(tmp_path, REGRAS, cliente(f))
    assert r == {"resultados": 3, "criadas": 2, "ja_gravadas": 1, "faltam": 0, "erros": [], "avisos": [], "antigas_descartadas": 0}
    assert [f.corpo(i)["properties"]["Chave"]["rich_text"][0]["text"]["content"] for i in (0, 1)] == ["gupy:2", "gupy:3"]


def test_sem_data_source_nao_chama_a_api():
    f = Falso()
    with pytest.raises(ErroNotion, match="data_source_id"):
        cliente(f).ler_vistas("", date(2026, 11, 1))
    assert f.pedidos == []


def test_gravar_envia_material_como_conteudo_da_pagina(tmp_path):
    filhos = [{"object": "block", "type": "divider", "divider": {}}]
    itens = [{"chave": "gupy:1", "propriedades": PROPS, "filhos": filhos}, {"chave": "gupy:2", "propriedades": PROPS}]
    (tmp_path / "resultados.json").write_text(json.dumps(itens), encoding="utf-8")
    f = Falso({"id": "p1"}, {"id": "p2"})
    gravar(tmp_path, REGRAS, cliente(f))
    assert f.corpo(0)["children"] == filhos and "children" not in f.corpo(1)


def test_gravar_sobe_pdf_e_preenche_coluna_curriculo(tmp_path):
    pdf = tmp_path / "cv.pdf"
    pdf.write_bytes(b"%PDF-1.4 teste")
    itens = [{"chave": "gupy:1", "propriedades": PROPS, "pdf": str(pdf),
              "filhos": [{"object": "block", "type": "divider", "divider": {}}]}]
    (tmp_path / "resultados.json").write_text(json.dumps(itens), encoding="utf-8")
    f = Falso({"id": "up1", "upload_url": "x"}, {"id": "up1", "status": "uploaded"}, {"id": "p1"})
    r = gravar(tmp_path, REGRAS, cliente(f))
    assert r["criadas"] == 1 and r["avisos"] == []
    assert f.corpo(0) == {"filename": "cv.pdf", "content_type": "application/pdf"}
    envio = f.pedidos[1]
    assert envio.full_url.endswith("/file_uploads/up1/send") and b"%PDF-1.4 teste" in envio.data
    assert "multipart/form-data" in envio.get_header("Content-type")
    pagina = f.corpo(2)
    assert pagina["properties"]["Currículo"] == {
        "files": [{"type": "file_upload", "file_upload": {"id": "up1"}, "name": "cv.pdf"}]}
    assert [b["type"] for b in pagina["children"]] == ["divider"]


def test_gravar_sem_pdf_quando_upload_falha(tmp_path):
    pdf = tmp_path / "cv.pdf"
    pdf.write_bytes(b"x")
    (tmp_path / "resultados.json").write_text(json.dumps([{"chave": "gupy:1", "propriedades": PROPS, "pdf": str(pdf)}]))
    f = Falso(erro_http(400, {"message": "ruim"}), {"id": "p1"})
    r = gravar(tmp_path, REGRAS, cliente(f))
    assert r["criadas"] == 1 and "PDF não anexado" in r["avisos"][0]
    assert "children" not in f.corpo(1) and "Currículo" not in f.corpo(1)["properties"]


def test_gravar_descarta_antigas_nao_enviadas(tmp_path):
    (tmp_path / "resultados.json").write_text("[]", encoding="utf-8")
    regras = replace(REGRAS, limpeza_dias=15)
    f = Falso({"results": [{"id": "a1"}, {"id": "a2"}], "has_more": False}, {"id": "a1"}, {"id": "a2"})
    r = gravar(tmp_path, regras, cliente(f), date(2026, 12, 17))
    assert r["antigas_descartadas"] == 2
    filtro = f.corpo(0)["filter"]["and"]
    assert filtro[0] == {"property": "Encontrada", "date": {"before": "2026-12-02"}}
    assert filtro[1] == {"property": "Enviada", "checkbox": {"equals": False}}
    assert f.pedidos[1].full_url.endswith("/pages/a1") and f.pedidos[1].get_method() == "PATCH"
    assert f.corpo(1)["properties"]["Status"] == {"select": {"name": "Descartada"}}


def test_falha_na_limpeza_vira_aviso(tmp_path):
    (tmp_path / "resultados.json").write_text("[]", encoding="utf-8")
    f = Falso(erro_http(400, {"message": "ruim"}))
    r = gravar(tmp_path, replace(REGRAS, limpeza_dias=15), cliente(f), date(2026, 12, 17))
    assert r["antigas_descartadas"] == 0 and "limpeza" in r["avisos"][0]
