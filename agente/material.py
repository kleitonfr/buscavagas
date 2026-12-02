"""Material por vaga (etapa 3): currículo ajustado e texto de apresentação para as vagas de "Envie você".

O agente escreve só o que muda por vaga (qual currículo base, resumo, ordem dos projetos, apresentação) em
trabalho/material/<arquivo>. O código valida e monta o currículo a partir de curriculos/<base>.md, que o
usuário aprovou: experiência, formação e certificações ficam como estão (datas da mais recente para a mais
antiga). Nada que a vaga pede e o perfil não cobre pode aparecer no texto.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from agente.analise import Analise
from agente.vaga import normalizar

BASES = ("dados", "dev")
MAX_RESUMO = 700
MAX_APRESENTACAO = 1500
_PROJETO = re.compile(r"^- \*\*(.+?)\*\*")


class ErroMaterial(ValueError):
    """Material malformado ou que cita algo que o perfil não comprova."""


@dataclass
class Material:
    base: str
    resumo: str
    projetos: list[str]
    apresentacao: str
    objetivo: str = ""  # cargo em "Objetivo profissional" no PDF (padrão: título do currículo base)


def projetos_da_base(base_md: str) -> list[str]:
    """Títulos (em negrito) dos itens da seção "## Projetos" do currículo base."""
    titulos, dentro = [], False
    for linha in base_md.splitlines():
        if linha.startswith("## "):
            dentro = linha.strip() == "## Projetos"
            continue
        m = _PROJETO.match(linha) if dentro else None
        if m:
            titulos.append(m.group(1))
    return titulos


def _termos_nao_cobertos(analise: Analise) -> list[str]:
    return [r.texto for r in analise.requisitos if r.cobertura == "nao" and r.texto.strip()]


def _cita(texto: str, termo: str) -> bool:
    t, alvo = normalizar(termo), f" {normalizar(texto)} "
    return bool(t) and f" {t} " in alvo


def validar_material(dados: dict, bases: dict[str, str], analise: Analise) -> Material:
    if not isinstance(dados, dict):
        raise ErroMaterial("o material deve ser um objeto JSON")
    base = dados.get("base")
    if base not in BASES or base not in bases:
        raise ErroMaterial(f"base inválida ({base!r}); use um de {BASES}")
    resumo = str(dados.get("resumo") or "").strip()
    apresentacao = str(dados.get("apresentacao") or "").strip()
    if not resumo or len(resumo) > MAX_RESUMO:
        raise ErroMaterial(f"resumo vazio ou com mais de {MAX_RESUMO} caracteres")
    if not apresentacao or len(apresentacao) > MAX_APRESENTACAO:
        raise ErroMaterial(f"apresentacao vazia ou com mais de {MAX_APRESENTACAO} caracteres")
    disponiveis = projetos_da_base(bases[base])
    projetos = [str(p) for p in (dados.get("projetos") or [])]
    desconhecidos = [p for p in projetos if p not in disponiveis]
    if desconhecidos:
        raise ErroMaterial(f"projetos fora do currículo {base}: {desconhecidos}; use {disponiveis}")
    if len(set(projetos)) != len(projetos):
        raise ErroMaterial("projeto repetido")
    for termo in _termos_nao_cobertos(analise):
        for campo, texto in (("resumo", resumo), ("apresentacao", apresentacao)):
            if _cita(texto, termo):
                raise ErroMaterial(f"{campo} cita requisito que o perfil não cobre: {termo!r}")
    objetivo = str(dados.get("objetivo") or "").strip()
    if len(objetivo) > 60:
        raise ErroMaterial("objetivo com mais de 60 caracteres")
    return Material(base, resumo, projetos, apresentacao, objetivo)


def carregar_material(caminho: Path, bases: dict[str, str], analise: Analise) -> Material:
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:
        raise ErroMaterial(f"JSON inválido em {caminho}: {e}") from None
    return validar_material(dados, bases, analise)


def montar_curriculo(base_md: str, material: Material) -> str:
    """Currículo base com o resumo trocado e os projetos escolhidos primeiro (os demais seguem na ordem base)."""
    linhas = base_md.splitlines()
    saida: list[str] = []
    i = 0
    while i < len(linhas):
        linha = linhas[i]
        if linha.strip() == "## Resumo":
            saida += [linha, material.resumo]
            i += 1
            while i < len(linhas) and not linhas[i].startswith("## "):
                i += 1
            saida.append("")
            continue
        if linha.strip() == "## Projetos":
            itens, j = [], i + 1
            while j < len(linhas) and not linhas[j].startswith("## "):
                if linhas[j].strip():
                    itens.append(linhas[j])
                j += 1
            def titulo(l):
                m = _PROJETO.match(l)
                return m.group(1) if m else None
            escolhidos = [l for p in material.projetos for l in itens if titulo(l) == p]
            resto = [l for l in itens if titulo(l) not in material.projetos]
            saida += [linha] + escolhidos + resto + [""]
            i = j
            continue
        saida.append(linha)
        i += 1
    return "\n".join(saida).rstrip() + "\n"


# --- Blocos do Notion -------------------------------------------------------------------------------------

def _rico(texto: str) -> list[dict]:
    """Texto com **negrito** em rich_text do Notion (pedaços de até 2000 caracteres)."""
    partes = []
    for k, pedaco in enumerate(re.split(r"\*\*", texto)):
        for n in range(0, len(pedaco), 2000):
            trecho = pedaco[n:n + 2000]
            if trecho:
                partes.append({"type": "text", "text": {"content": trecho}, "annotations": {"bold": k % 2 == 1}})
    return partes or [{"type": "text", "text": {"content": ""}}]


def _bloco(tipo: str, texto: str) -> dict:
    return {"object": "block", "type": tipo, tipo: {"rich_text": _rico(texto)}}


def markdown_para_blocos(md: str) -> list[dict]:
    blocos = []
    for linha in md.splitlines():
        s = linha.strip()
        if not s:
            continue
        if s.startswith("### "):
            blocos.append(_bloco("heading_3", s[4:]))
        elif s.startswith("## "):
            blocos.append(_bloco("heading_3", s[3:]))
        elif s.startswith("# "):
            blocos.append(_bloco("heading_3", s[2:]))
        elif s.startswith("- "):
            blocos.append(_bloco("bulleted_list_item", s[2:]))
        else:
            blocos.append(_bloco("paragraph", s.strip("*") if s.startswith("*") and s.endswith("*") and not s.startswith("**") else s))
    return blocos


def blocos_do_material(material: Material, curriculo_md: str) -> list[dict]:
    blocos = [_bloco("heading_2", "Texto de apresentação")]
    blocos += [_bloco("paragraph", p.strip()) for p in material.apresentacao.split("\n") if p.strip()]
    blocos.append({"object": "block", "type": "divider", "divider": {}})
    blocos.append(_bloco("heading_2", f"Currículo ajustado (base: {material.base})"))
    blocos += markdown_para_blocos(curriculo_md)
    return blocos[:100]  # limite de filhos por pedido na API
