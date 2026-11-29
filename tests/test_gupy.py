from pathlib import Path

from agente.fontes.gupy import carregar_gupy

FIX = Path(__file__).parent / "fixtures"


def test_item_com_faixa_salarial():
    v = carregar_gupy(FIX / "gupy_busca.json")[0]
    assert (v.titulo, v.empresa, v.cidade, v.modalidade) == ("Marketing - Analista Junior de Dados & IA", "Finx", "Ribeirão Preto", "on-site")
    assert (v.salario_min, v.salario_max, v.publicada_em, v.destino) == (2500, 3500, "2026-11-17", "gupy")
    assert v.chave() == "gupy:12903326"


def test_item_sem_salario_sem_cidade_pagina_generica():
    v = carregar_gupy(FIX / "gupy_busca.json")[1]
    assert v.empresa == "bancorbras" and v.cidade is None and v.modalidade == "remote"
    assert v.salario_min is None and v.salario_max is None


def test_pagina_confidencial_vira_empresa_confidencial():
    import json
    from agente.fontes.gupy import de_gupy
    item = json.loads((FIX / "gupy_busca.json").read_text(encoding="utf-8"))[0]
    item["isConfidentialCareerPage"] = True
    assert de_gupy(item).empresa == "Confidencial"


def test_salario_por_hora_ou_baixa_confianca_e_ignorado():
    import json
    from agente.fontes.gupy import de_gupy
    item = json.loads((FIX / "gupy_busca.json").read_text(encoding="utf-8"))[0]
    item["salary"] = {"status": "disclosed", "min": 110, "max": 110, "period": "hourly", "confidence": "low"}
    v = de_gupy(item)
    assert v.salario_min is None and v.salario_max is None
    item["salary"] = {"status": "range", "min": 2500, "max": 3500, "period": "monthly", "confidence": "low"}
    assert de_gupy(item).salario_max is None


def _regras_busca():
    from dataclasses import replace
    from agente.config import carregar_regras
    return replace(carregar_regras(FIX / "regras.yaml"), termos_busca={"dados": ["analista de dados"], "dev": ["PHP"]},
                   empresas_alvo=["Caju"], modalidades=["remote", "hybrid"], gupy_tipos=["a", "b"])


def test_buscar_pesquisa_termos_e_empresas_excluindo_vistas():
    from agente.fontes.gupy import buscar
    pedidos = []

    def chamar(argumentos):
        pedidos.append(argumentos)
        return [{"id": 1, "name": "repetida"}, {"id": len(pedidos) + 1, "name": "x"}]

    itens, falhas = buscar(_regras_busca(), {"gupy:10", "li:99", "txt:a|b|c", "gupy:7"}, chamar=chamar)
    assert falhas == []
    assert [p.get("term") for p in pedidos] == ["analista de dados", "PHP", None]
    assert pedidos[2]["careerPageName"] == "Caju" and "careerPageName" not in pedidos[0]
    assert pedidos[0] == {"term": "analista de dados", "sortBy": "publishedDate", "limit": 5,
                          "jobTypes": "a,b", "workplaceTypes": "remote,hybrid", "excludeIds": "10,7"}
    assert [i["id"] for i in itens] == [1, 2, 3, 4]  # sem repetir id entre buscas


def test_buscar_sem_vistas_nao_manda_exclude_ids():
    from agente.fontes.gupy import buscar
    pedidos = []
    buscar(_regras_busca(), set(), chamar=lambda a: pedidos.append(a) or [])
    assert all("excludeIds" not in p for p in pedidos)


def test_buscar_falha_para_mantem_coletado_e_diz_o_motivo():
    from agente.fontes.gupy import buscar
    chamadas = []

    def chamar(argumentos):
        chamadas.append(argumentos)
        if len(chamadas) == 2:
            raise OSError("Tunnel connection failed: 403 Forbidden")
        return [{"id": 1}]

    itens, falhas = buscar(_regras_busca(), set(), chamar=chamar)
    assert itens == [{"id": 1}] and len(chamadas) == 2
    assert len(falhas) == 1 and falhas[0].startswith("gupy (") and "403 Forbidden" in falhas[0]


def _sse(obj):
    import json
    return "event: message\ndata: " + json.dumps(obj, ensure_ascii=False) + "\n\n"


def test_ler_resposta_mcp_extrai_vagas():
    import json
    from agente.fontes.gupy import ler_resposta
    texto = json.dumps({"data": {"data": [{"id": 5, "name": "Análise x"}], "pagination": {}}}, ensure_ascii=False)
    resp = _sse({"result": {"content": [{"type": "text", "text": texto}]}, "id": 2, "jsonrpc": "2.0"})
    assert ler_resposta(resp)[0]["id"] == 5


def test_ler_resposta_mcp_com_erro_levanta():
    import pytest
    from agente.fontes.gupy import ler_resposta
    for resp in (_sse({"error": {"code": -1, "message": "ruim"}, "id": 2}),
                 _sse({"result": {"isError": True, "content": [{"type": "text", "text": "limite"}]}, "id": 2}),
                 "<html>bloqueado</html>"):
        with pytest.raises(ValueError):
            ler_resposta(resp)
