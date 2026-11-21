"""Modelo de vaga, chave de identidade, destino de candidatura e deduplicação."""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, fields
from urllib.parse import urlparse

ABREVIACOES = {"jr": "junior", "pl": "pleno", "sr": "senior"}

HOSTS_SITE_CARREIRA = (
    "myworkdayjobs.com", "greenhouse.io", "lever.co", "inhire.app", "solides.jobs",
    "kenoby.com", "recrutei.com.br", "abler.com.br", "pandape.com.br", "99jobs.com",
    "smartrecruiters.com", "breezy.hr", "taleo.net",
)


@dataclass
class Vaga:
    fonte: str  # "gupy" | "linkedin"
    id_fonte: str
    titulo: str
    empresa: str
    cidade: str | None
    modalidade: str | None  # "remote" | "hybrid" | "on-site" | None
    url: str
    url_candidatura: str | None
    destino: str  # "gupy" | "site_carreira" | "linkedin_simplificada" | "desconhecido"
    descricao: str
    publicada_em: str | None  # YYYY-MM-DD
    salario_min: float | None
    salario_max: float | None

    def chave(self) -> str:
        id_gupy = extrair_id_gupy(self.url_candidatura or self.url)
        if id_gupy:
            return f"gupy:{id_gupy}"
        return f"txt:{normalizar(self.empresa)}|{normalizar(self.titulo)}|{normalizar(self.cidade)}"

    def id_alternativo(self) -> str:
        prefixo = "li" if self.fonte == "linkedin" else self.fonte
        return f"{prefixo}:{self.id_fonte}"

    def para_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def de_dict(cls, d: dict) -> "Vaga":
        nomes = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in nomes})


def normalizar(texto: str | None) -> str:
    if not texto:
        return ""
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    limpo = re.sub(r"[^a-z0-9]+", " ", sem_acento.lower())
    tokens = [ABREVIACOES.get(t, t) for t in limpo.split()]
    return " ".join(tokens)


def extrair_id_gupy(url: str | None) -> str | None:
    if not url:
        return None
    try:
        partes = urlparse(url)
    except ValueError:
        return None
    host = (partes.hostname or "").lower()
    if not (host == "gupy.io" or host.endswith(".gupy.io")):
        return None
    m = re.search(r"/jobs?/(\d+)(?:[/?#]|$)", partes.path)
    if m:
        return m.group(1)
    m = re.search(r"/job/([A-Za-z0-9+/_-]+={0,2})(?:[/?#]|$)", partes.path)
    if m:
        bruto = m.group(1)
        bruto += "=" * (-len(bruto) % 4)
        try:
            dados = json.loads(base64.urlsafe_b64decode(bruto).decode("utf-8"))
        except (binascii.Error, ValueError, UnicodeDecodeError):
            return None
        job_id = dados.get("jobId") if isinstance(dados, dict) else None
        if job_id is not None and str(job_id).isdigit():
            return str(job_id)
    return None


def classificar_destino(url: str | None) -> str:
    if not url:
        return "desconhecido"
    host = (urlparse(url).hostname or "").lower()
    if host == "gupy.io" or host.endswith(".gupy.io"):
        return "gupy"
    if any(h in host for h in HOSTS_SITE_CARREIRA):
        return "site_carreira"
    return "desconhecido"


def deduplicar(vagas: list[Vaga], vistas: set[str]) -> list[Vaga]:
    resultado: list[Vaga] = []
    posicao: dict[str, int] = {}
    for v in vagas:
        if v.chave() in vistas or v.id_alternativo() in vistas:
            continue
        k = v.chave()
        if k in posicao:
            i = posicao[k]
            if v.fonte == "gupy" and resultado[i].fonte != "gupy":
                resultado[i] = v
            continue
        posicao[k] = len(resultado)
        resultado.append(v)
    return resultado


def nome_arquivo(chave: str) -> str:
    return hashlib.sha1(chave.encode("utf-8")).hexdigest()[:16]
