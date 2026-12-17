"""Nota 0–100 e decisão para uma vaga já analisada (filtros duros, depois pesos)."""
from __future__ import annotations

import re
from dataclasses import dataclass

from agente.analise import Analise
from agente.config import Regras
from agente.vaga import Vaga, normalizar

NIVEL_LEGIVEL = {
    "estagio": "estágio", "trainee": "trainee", "junior": "júnior", "pleno": "pleno",
    "senior": "sênior", "especialista": "especialista", "lideranca": "liderança",
    "nao_informado": "nível não informado",
}
EMPRESAS_NAO_IDENTIFICADAS = {
    "", "confidencial", "empresa confidencial", "confidential", "sigilosa", "empresa sigilosa",
    "nao informada", "nao informado",
}
FRENTE_LEGIVEL = {"dados": "dados", "dev": "dev", "outra_tech": "outra área tech", "fora": "fora"}


@dataclass
class Resultado:
    nota: int
    decisao: str  # "descartar" | "fila_automatica" | "envie_voce"
    motivo: str


# Palavras do título que indicam cada nível rejeitável (após normalizar: "Sr"/"Sênior" viram "senior").
NIVEL_NO_TITULO = {
    "senior": {"senior"},
    "especialista": {"especialista", "specialist"},
    "lideranca": {"lider", "lideranca", "coordenador", "coordenadora", "coordinator", "gerente", "head", "lead",
                  "manager", "supervisor", "supervisora", "diretor", "diretora", "director"},
}


NIVEIS_ACEITAVEIS_NO_TITULO = {"junior", "pleno", "trainee", "estagio", "estagiario"}


def _descartar(motivo: str) -> Resultado:
    return Resultado(0, "descartar", motivo)


# "Greater Sao Paulo Area", "São Paulo e Região", "Região Metropolitana de Campinas" → a cidade.
_RUIDO_LOCAL = re.compile(r"\b(greater|area|metropolitan|metropolitana|region|regiao|e regiao|de|da|do)\b")


def cidade_base(cidade: str | None) -> str:
    return " ".join(_RUIDO_LOCAL.sub(" ", normalizar(cidade)).split())


def _na_lista(cidade: str | None, lista: list[str]) -> bool:
    return cidade_base(cidade) in {cidade_base(c) for c in lista}


def _filtro_local(modalidade, cidade, smax, regras: Regras) -> str | None:
    """Salário (piso), modalidade e cidade. Devolve o motivo do descarte ou None."""
    piso = regras.salario_minimo_excecao if regras.salario_minimo_excecao is not None else regras.salario_minimo
    if piso is not None and smax is not None and smax < piso:
        return f"salário até R$ {smax:.0f} < mínimo R$ {piso}"
    if modalidade == "on-site" and regras.cidades_presencial:
        # Presencial só nas cidades de cidades_presencial (cidade desconhecida não passa).
        if not _na_lista(cidade, regras.cidades_presencial):
            return "presencial fora das cidades aceitas para presencial"
        return None
    if modalidade is not None and modalidade not in regras.modalidades:
        return f"modalidade {modalidade} não aceita"
    if modalidade in ("on-site", "hybrid") and regras.cidades and cidade is not None:
        if not _na_lista(cidade, regras.cidades):
            return "presencial/híbrido fora das cidades aceitas"
    return None


def _cita(titulo_norm: str, termos: list[str]) -> bool:
    """O título (normalizado) contém algum dos termos (normalizados) como palavras inteiras."""
    alvo = f" {titulo_norm} "
    return any(t and f" {t} " in alvo for t in termos)


def afirmativa_outro_grupo_no_titulo(titulo: str, regras: Regras) -> bool:
    """Título indica vaga afirmativa só para grupos que não incluem o do usuário."""
    t = normalizar(titulo)
    return (_cita(t, regras.afirmativa_outros_grupos) and not _cita(t, regras.afirmativa_grupos_aceitos)
            and not _cita(t, regras.afirmativa_nao_exclusiva))


UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
# "Valinhos/SP": letras e espaços logo antes de "/UF" (para em "-", "|", "," etc.).
_CIDADE_BARRA_UF = re.compile(r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' ]*?)\s*/\s*([A-Za-z]{2})\b")


# Palavras de cargo: "Analista BI/BA" não é a cidade "Analista BI" na Bahia.
_NAO_E_CIDADE = {"analista", "desenvolvedor", "desenvolvedora", "engenheiro", "engenheira", "dev", "dados",
                 "bi", "cientista", "estagio", "estagiario", "pessoa", "vaga", "junior", "pleno", "senior",
                 "hibrida", "hibrido", "remoto", "presencial"}


def _parece_cidade(texto: str) -> bool:
    palavras = normalizar(texto).split()
    return bool(palavras) and not (set(palavras) & _NAO_E_CIDADE)


def cidade_no_titulo(titulo: str) -> str | None:
    """Cidade citada no título como "Cidade/UF" ou "... - Cidade - UF" (a Gupy às vezes informa outra)."""
    for trecho in re.split(r"[|,()–—]", titulo or ""):
        for m in _CIDADE_BARRA_UF.finditer(trecho):
            if m.group(2).upper() in UFS and _parece_cidade(m.group(1)):
                return m.group(1).strip()
        # "Analista - São Paulo - SP" sim; "Analista de BI - SP" não (sem trecho só para a cidade).
        partes = [x.strip(" .") for x in trecho.split(" - ")]
        if len(partes) >= 3 and partes[-1].upper() in UFS and _parece_cidade(partes[-2]):
            return partes[-2]
    return None


def filtro_previo(vaga: Vaga, regras: Regras) -> str | None:
    """Descartes que não precisam de análise (só dados da vaga). Roda antes do Claude analisar."""
    if normalizar(vaga.empresa) in EMPRESAS_NAO_IDENTIFICADAS:
        return "empresa não identificada"
    if afirmativa_outro_grupo_no_titulo(vaga.titulo, regras):
        return "vaga afirmativa para outro grupo"
    palavras = set(normalizar(vaga.titulo).split())
    # "Pleno/Sênior", "Jr/Pl/Sr": o título também cita um nível aceitável — a análise decide.
    if palavras & NIVEIS_ACEITAVEIS_NO_TITULO:
        return _filtro_local(vaga.modalidade, cidade_no_titulo(vaga.titulo) or vaga.cidade, vaga.salario_max, regras)
    for nivel in regras.niveis_rejeitados:
        if palavras & NIVEL_NO_TITULO.get(nivel, {nivel}):
            return f"nível {nivel} no título"
    return _filtro_local(vaga.modalidade, cidade_no_titulo(vaga.titulo) or vaga.cidade, vaga.salario_max, regras)


def _cobertura(reqs, obrigatorio: bool) -> tuple[float, int, int, int]:
    """Devolve (fração, sim, parcial, total) dos requisitos do tipo pedido."""
    lista = [r for r in reqs if r.obrigatorio == obrigatorio]
    if not lista:
        return 0.5, 0, 0, 0
    sim = sum(1 for r in lista if r.cobertura == "sim")
    parcial = sum(1 for r in lista if r.cobertura == "parcial")
    return (sim + 0.5 * parcial) / len(lista), sim, parcial, len(lista)


def _texto_cobertura(sim: int, parcial: int, total: int, rotulo: str) -> str:
    base = f"{sim}/{total} {rotulo}"
    return base + (f" (+{parcial} parcial)" if parcial else "")


def pontuar(vaga: Vaga, analise: Analise, regras: Regras) -> Resultado:
    # Valores da vaga têm prioridade; a análise preenche o que a vaga não traz.
    modalidade = vaga.modalidade or analise.modalidade
    # A cidade escrita no título vence: a Gupy às vezes informa outra (ex.: "Híbrida - Valinhos/SP" com "São Paulo").
    cidade = cidade_no_titulo(vaga.titulo) or vaga.cidade or analise.cidade
    smin = vaga.salario_min if vaga.salario_min is not None else analise.salario_min
    smax = vaga.salario_max if vaga.salario_max is not None else analise.salario_max

    # 1. Filtros duros, nesta ordem.
    if normalizar(vaga.empresa) in EMPRESAS_NAO_IDENTIFICADAS:
        return _descartar("empresa não identificada")
    if analise.afirmativa == "outro_grupo" or afirmativa_outro_grupo_no_titulo(vaga.titulo, regras):
        return _descartar("vaga afirmativa para outro grupo")
    if analise.nivel in regras.niveis_rejeitados:
        return _descartar(f"nível {analise.nivel} rejeitado")
    if analise.frente == "fora":
        return _descartar("fora das frentes")
    # Experiência profissional obrigatória que o perfil não tem (tempo na área, função ou setor): descarta.
    sem_exp = [r.texto for r in analise.requisitos if r.experiencia and r.obrigatorio and r.cobertura == "nao"]
    if sem_exp:
        return _descartar("exige experiência que o perfil não tem: " + "; ".join(sem_exp)[:150])
    # LinkedIn: o anúncio mostra a cidade mas quase nunca a modalidade. Se nem a vaga nem a análise disserem que é
    # remota ou híbrida e a cidade estiver fora da lista, trata como presencial fora das cidades aceitas.
    if (modalidade is None and vaga.fonte == "linkedin" and regras.cidades and cidade
            and normalizar(cidade) not in ("brasil", "brazil") and not _na_lista(cidade, regras.cidades)):
        return _descartar(f"modalidade não informada e cidade fora das aceitas ({cidade})")
    local = _filtro_local(modalidade, cidade, smax, regras)
    if local:
        return _descartar(local)

    # 2. Nota.
    cob_obr, sim_obr, par_obr, n_obr = _cobertura(analise.requisitos, True)
    cob_des, sim_des, par_des, n_des = _cobertura(analise.requisitos, False)
    if analise.nivel in regras.niveis_aceitos:
        enc_nivel = 1.0
    elif analise.nivel == "nao_informado":
        enc_nivel = 0.7
    else:
        enc_nivel = 0.5
    enc_frente = 0.6 if analise.frente == "outra_tech" else 1.0
    p = regras.pesos
    sinais = len(analise.sinais_carreira)
    bonus = min(sinais * p.bonus_carreira_por_sinal, p.bonus_carreira_max)
    bruto = (p.obrigatorios * cob_obr + p.desejaveis * cob_des
             + p.nivel * enc_nivel + p.frente * enc_frente + bonus)
    nota = min(100, int(bruto + 0.5))

    # 3. Motivo.
    if n_obr:
        partes = [_texto_cobertura(sim_obr, par_obr, n_obr, "obrigatórios")]
    else:
        partes = ["sem requisitos claros"]
    if n_des:
        partes.append(_texto_cobertura(sim_des, par_des, n_des, "desejáveis"))
    else:
        partes.append("sem desejáveis")
    partes.append(NIVEL_LEGIVEL.get(analise.nivel, analise.nivel))
    partes.append(FRENTE_LEGIVEL.get(analise.frente, analise.frente))
    if sinais:
        partes.append("+carreira")

    # Requisito central: sem cobertura → abaixo do corte; parcial → teto configurável.
    centrais = [r for r in analise.requisitos if r.obrigatorio and r.central]
    sem = [r for r in centrais if r.cobertura == "nao"]
    parciais = [r for r in centrais if r.cobertura == "parcial"]
    if sem:
        nota = min(nota, regras.corte - 1)
        partes.append("sem requisito central: " + "; ".join(r.texto for r in sem))
    elif parciais:
        nota = min(nota, regras.nota_maxima_central_parcial)
        partes.append("requisito central parcial: " + "; ".join(r.texto for r in parciais))
    # Vaga sem requisitos claros não tem encaixe comprovado: fica abaixo do corte.
    if not n_obr:
        nota = min(nota, regras.corte - 1)
    motivo = ", ".join(partes)

    # Faixa de exceção do salário: entre o piso e o mínimo, só passa com nota alta.
    if (regras.salario_minimo_excecao is not None and regras.salario_minimo is not None
            and smax is not None and smax < regras.salario_minimo):
        if nota < regras.nota_minima_excecao_salario:
            return Resultado(nota, "descartar",
                             f"salário até R$ {smax:.0f} < mínimo R$ {regras.salario_minimo} "
                             f"(nota {nota} < {regras.nota_minima_excecao_salario} para exceção)")
        motivo += f", salário até R$ {smax:.0f} aceito pela nota"

    # 4. Decisão.
    if nota < regras.corte:
        decisao = "descartar"
    elif vaga.destino in ("gupy", "site_carreira"):
        decisao = "fila_automatica"
    else:
        decisao = "envie_voce"
    return Resultado(nota, decisao, motivo)
