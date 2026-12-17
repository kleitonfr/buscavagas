"""Schema e validação da análise de vaga feita pelo Claude (ver roteiros/analisar-vaga.md)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from agente.config import Perfil

FRENTES = ("dados", "dev", "outra_tech", "fora")
NIVEIS = ("estagio", "trainee", "junior", "pleno", "senior", "especialista", "lideranca", "nao_informado")
COBERTURAS = ("sim", "parcial", "nao")
MODALIDADES = ("remote", "hybrid", "on-site")
# Vaga afirmativa: "nao" (não é), "inclui_perfil" (inclui o grupo do usuário), "outro_grupo" (exclusiva de outro).
AFIRMATIVAS = ("nao", "inclui_perfil", "outro_grupo")


class ErroAnalise(ValueError):
    """Análise malformada ou com cobertura que não existe no perfil."""


@dataclass
class Requisito:
    texto: str
    obrigatorio: bool
    cobertura: str
    habilidade_id: str | None
    central: bool = False  # requisito que define a vaga (ex.: a linguagem principal); só em obrigatório
    experiencia: bool = False  # pede experiência profissional prévia (tempo, função ou setor)


@dataclass
class Analise:
    frente: str
    nivel: str
    requisitos: list[Requisito]
    sinais_carreira: list[str]
    modalidade: str | None
    cidade: str | None
    salario_min: float | None
    salario_max: float | None
    afirmativa: str = "nao"


def _enum(valor, validos: tuple, campo: str):
    if valor not in validos:
        raise ErroAnalise(f"{campo} inválido ({valor!r}); use um de {validos}")
    return valor


def _salario(valor, campo: str) -> float | None:
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ErroAnalise(f"{campo} inválido ({valor!r}); use número em reais por mês ou null")
    return float(valor)


def validar_analise(dados: dict, perfil: Perfil) -> Analise:
    if not isinstance(dados, dict):
        raise ErroAnalise("a análise deve ser um objeto JSON")
    frente = _enum(dados.get("frente"), FRENTES, "frente")
    nivel = _enum(dados.get("nivel"), NIVEIS, "nivel")

    requisitos: list[Requisito] = []
    for i, r in enumerate(dados.get("requisitos") or []):
        if not isinstance(r, dict):
            raise ErroAnalise(f"requisito {i} deve ser um objeto")
        cobertura = _enum(r.get("cobertura"), COBERTURAS, f"requisito {i}: cobertura")
        hid = r.get("habilidade_id")
        if cobertura in ("sim", "parcial") and not hid:
            raise ErroAnalise(f"requisito {i}: cobertura {cobertura!r} exige habilidade_id")
        if hid is not None and hid not in perfil.ids():
            raise ErroAnalise(f"requisito {i}: habilidade '{hid}' não existe no perfil")
        central = bool(r.get("central", False))
        if central and not r.get("obrigatorio"):
            raise ErroAnalise(f"requisito {i}: central só pode ser obrigatório")
        requisitos.append(Requisito(
            texto=str(r.get("texto") or ""),
            obrigatorio=bool(r.get("obrigatorio")),
            cobertura=cobertura,
            habilidade_id=hid,
            central=central,
            experiencia=bool(r.get("experiencia", False)),
        ))

    modalidade = dados.get("modalidade")
    if modalidade is not None:
        _enum(modalidade, MODALIDADES, "modalidade")
    salario_min = _salario(dados.get("salario_min"), "salario_min")
    salario_max = _salario(dados.get("salario_max"), "salario_max")
    return Analise(
        frente=frente,
        nivel=nivel,
        requisitos=requisitos,
        sinais_carreira=[str(s) for s in (dados.get("sinais_carreira") or [])],
        modalidade=modalidade,
        cidade=dados.get("cidade") or None,
        salario_min=salario_min,
        salario_max=salario_max,
        afirmativa=_enum(dados.get("afirmativa", "nao"), AFIRMATIVAS, "afirmativa"),
    )


def carregar_analise(caminho: Path, perfil: Perfil) -> Analise:
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        raise ErroAnalise(f"JSON inválido em {caminho}: {e}") from None
    return validar_analise(dados, perfil)
