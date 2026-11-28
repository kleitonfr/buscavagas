"""Converte itens do conector Gupy (search_jobs) em Vaga."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

from agente.vaga import Vaga, normalizar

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
