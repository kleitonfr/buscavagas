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
