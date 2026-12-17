"""Carregar e validar perfil.yaml e regras.yaml.

CLI: python -m agente.config verificar <pasta>  →  imprime OK (saída 0) ou o erro (saída 1).
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from agente.vaga import normalizar

NIVEIS_HABILIDADE = ("basico", "intermediario", "avancado")


class ErroConfig(ValueError):
    """Configuração inválida; a mensagem diz o que corrigir."""


@dataclass
class Habilidade:
    id: str
    nome: str
    sinonimos: list[str]
    nivel: str | None  # opcional; não entra na nota
    evidencia: str


@dataclass
class Perfil:
    nome: str
    cidade: str
    resumo: str
    habilidades: list[Habilidade]
    experiencias: list[dict]
    projetos: list[dict]
    formacao: list[dict]

    def ids(self) -> set[str]:
        return {h.id for h in self.habilidades}

    def habilidade(self, id: str) -> Habilidade | None:
        for h in self.habilidades:
            if h.id == id:
                return h
        return None


@dataclass
class Pesos:
    obrigatorios: int = 55
    desejaveis: int = 15
    nivel: int = 15
    frente: int = 15
    bonus_carreira_por_sinal: int = 5
    bonus_carreira_max: int = 10


@dataclass
class Regras:
    corte: int = 65
    niveis_aceitos: list[str] = field(default_factory=list)
    niveis_rejeitados: list[str] = field(default_factory=list)
    salario_minimo: int | None = None
    # Faixa de exceção: salário entre salario_minimo_excecao e salario_minimo só passa com nota alta.
    salario_minimo_excecao: int | None = None
    nota_minima_excecao_salario: int = 80
    # Requisito central só parcialmente coberto limita a nota (sem cobertura: fica abaixo do corte).
    nota_maxima_central_parcial: int = 80
    # Padrão: sem restrição de modalidade (o plano fixa remote+hybrid em config/regras.yaml).
    modalidades: list[str] = field(default_factory=lambda: ["remote", "hybrid", "on-site"])
    cidades: list[str] = field(default_factory=list)
    # Presencial aceito só nestas cidades (vazio: presencial segue a lista de modalidades).
    cidades_presencial: list[str] = field(default_factory=list)
    termos_busca: dict[str, list[str]] = field(default_factory=dict)
    linkedin_local: str = "Brasil"
    gupy_tipos: list[str] = field(default_factory=lambda: ["vacancy_type_effective", "vacancy_type_trainee"])
    empresas_alvo: list[str] = field(default_factory=list)
    max_dias_publicacao: int = 7
    max_analises_por_ciclo: int = 40
    envios_por_ciclo: int = 5
    pesos: Pesos = field(default_factory=Pesos)
    notion_data_source_id: str = ""
    # LinkedIn via Apify; max_itens 0 = desligado (usa a busca pública).
    apify_max_itens: int = 0
    apify_max_usd: float = 0.10
    apify_local: str = "Brazil"
    # Vagas afirmativas: termos (já normalizados) do título que indicam grupo aceito ou outro grupo.
    afirmativa_grupos_aceitos: list[str] = field(default_factory=list)
    afirmativa_outros_grupos: list[str] = field(default_factory=list)
    afirmativa_nao_exclusiva: list[str] = field(default_factory=list)
    # Material por vaga (etapa 3): só "Envie você" com nota >= material_nota_minima, até material_max por ciclo.
    material_nota_minima: int = 75
    material_max: int = 0
    # Vagas abertas ("Envie você"/"Fila automática") não enviadas, encontradas há mais de N dias, viram
    # "Descartada" a cada ciclo (0 desliga).
    limpeza_dias: int = 0


def _ler_yaml(caminho: Path) -> dict:
    try:
        dados = yaml.safe_load(Path(caminho).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ErroConfig(f"arquivo não encontrado: {caminho}") from None
    except yaml.YAMLError as e:
        raise ErroConfig(f"YAML inválido em {caminho}: {e}") from None
    if dados is None:
        return {}
    if not isinstance(dados, dict):
        raise ErroConfig(f"{caminho} deve ser um mapeamento (chave: valor)")
    return dados


def carregar_perfil(caminho: Path) -> Perfil:
    d = _ler_yaml(caminho)
    habilidades: list[Habilidade] = []
    ids_vistos: set[str] = set()
    for item in d.get("habilidades") or []:
        hid = str(item.get("id") or "").strip()
        if not hid:
            raise ErroConfig("habilidade sem id")
        if hid in ids_vistos:
            raise ErroConfig(f"id de habilidade duplicado: {hid}")
        ids_vistos.add(hid)
        nivel = item.get("nivel")
        if nivel is not None and nivel not in NIVEIS_HABILIDADE:
            raise ErroConfig(f"habilidade {hid}: nivel inválido ({nivel!r}); use um de {NIVEIS_HABILIDADE}")
        evidencia = str(item.get("evidencia") or "").strip()
        if not evidencia:
            raise ErroConfig(f"habilidade {hid}: falta evidencia (onde se comprova)")
        habilidades.append(Habilidade(
            id=hid,
            nome=str(item.get("nome") or hid),
            sinonimos=[str(s) for s in (item.get("sinonimos") or [])],
            nivel=nivel,
            evidencia=evidencia,
        ))
    return Perfil(
        nome=str(d.get("nome") or ""),
        cidade=str(d.get("cidade") or ""),
        resumo=str(d.get("resumo") or ""),
        habilidades=habilidades,
        experiencias=list(d.get("experiencias") or []),
        projetos=list(d.get("projetos") or []),
        formacao=list(d.get("formacao") or []),
    )


def carregar_regras(caminho: Path) -> Regras:
    d = _ler_yaml(caminho)
    p = d.get("pesos") or {}
    pesos = Pesos(
        obrigatorios=int(p.get("obrigatorios", 55)),
        desejaveis=int(p.get("desejaveis", 15)),
        nivel=int(p.get("nivel", 15)),
        frente=int(p.get("frente", 15)),
        bonus_carreira_por_sinal=int(p.get("bonus_carreira_por_sinal", 5)),
        bonus_carreira_max=int(p.get("bonus_carreira_max", 10)),
    )
    principais = pesos.obrigatorios + pesos.desejaveis + pesos.nivel + pesos.frente
    if principais != 100:
        raise ErroConfig(f"pesos principais devem somar 100 (somam {principais})")
    notion = d.get("notion") or {}
    apify = d.get("apify") or {}
    afirmativas = d.get("afirmativas") or {}
    material = d.get("material") or {}
    salario = d.get("salario_minimo")
    excecao = d.get("salario_minimo_excecao")
    if salario is not None and excecao is not None and int(excecao) > int(salario):
        raise ErroConfig(f"salario_minimo_excecao ({excecao}) deve ser menor ou igual a salario_minimo ({salario})")
    return Regras(
        corte=int(d.get("corte", 65)),
        niveis_aceitos=list(d.get("niveis_aceitos") or []),
        niveis_rejeitados=list(d.get("niveis_rejeitados") or []),
        salario_minimo=int(salario) if salario is not None else None,
        salario_minimo_excecao=int(excecao) if excecao is not None else None,
        nota_minima_excecao_salario=int(d.get("nota_minima_excecao_salario", 80)),
        nota_maxima_central_parcial=int(d.get("nota_maxima_central_parcial", 80)),
        modalidades=list(d.get("modalidades") or ["remote", "hybrid", "on-site"]),
        cidades=[str(c) for c in (d.get("cidades") or [])],
        cidades_presencial=[str(c) for c in (d.get("cidades_presencial") or [])],
        termos_busca={str(k): [str(t) for t in v] for k, v in (d.get("termos_busca") or {}).items()},
        linkedin_local=str(d.get("linkedin_local") or "Brasil"),
        gupy_tipos=list(d.get("gupy_tipos") or ["vacancy_type_effective", "vacancy_type_trainee"]),
        empresas_alvo=[str(e) for e in (d.get("empresas_alvo") or [])],
        max_dias_publicacao=int(d.get("max_dias_publicacao", 7)),
        max_analises_por_ciclo=int(d.get("max_analises_por_ciclo", 40)),
        envios_por_ciclo=int(d.get("envios_por_ciclo", 5)),
        pesos=pesos,
        notion_data_source_id=str(notion.get("data_source_id") or ""),
        apify_max_itens=int(apify.get("max_itens", 0)),
        apify_max_usd=float(apify.get("max_usd", 0.10)),
        apify_local=str(apify.get("local") or "Brazil"),
        afirmativa_grupos_aceitos=[normalizar(t) for t in (afirmativas.get("grupos_aceitos") or [])],
        afirmativa_outros_grupos=[normalizar(t) for t in (afirmativas.get("outros_grupos") or [])],
        afirmativa_nao_exclusiva=[normalizar(t) for t in (afirmativas.get("nao_exclusiva") or [])],
        material_nota_minima=int(material.get("nota_minima", 75)),
        material_max=int(material.get("max_por_ciclo", 0)),
        limpeza_dias=int((d.get("limpeza") or {}).get("dias", 0)),
    )


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[0] != "verificar":
        print("uso: python -m agente.config verificar <pasta>", file=sys.stderr)
        return 2
    pasta = Path(argv[1])
    try:
        carregar_perfil(pasta / "perfil.yaml")
        carregar_regras(pasta / "regras.yaml")
    except ErroConfig as e:
        print(f"ERRO: {e}")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
