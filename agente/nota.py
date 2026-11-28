"""Nota 0–100 e decisão para uma vaga já analisada (filtros duros, depois pesos)."""
from __future__ import annotations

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


def _descartar(motivo: str) -> Resultado:
    return Resultado(0, "descartar", motivo)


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
    cidade = vaga.cidade or analise.cidade
    smin = vaga.salario_min if vaga.salario_min is not None else analise.salario_min
    smax = vaga.salario_max if vaga.salario_max is not None else analise.salario_max

    # 1. Filtros duros, nesta ordem.
    if normalizar(vaga.empresa) in EMPRESAS_NAO_IDENTIFICADAS:
        return _descartar("empresa não identificada")
    if analise.nivel in regras.niveis_rejeitados:
        return _descartar(f"nível {analise.nivel} rejeitado")
    if analise.frente == "fora":
        return _descartar("fora das frentes")
    # Piso absoluto: a faixa de exceção (se houver) ou o mínimo.
    piso = regras.salario_minimo_excecao if regras.salario_minimo_excecao is not None else regras.salario_minimo
    if piso is not None and smax is not None and smax < piso:
        return _descartar(f"salário até R$ {smax:.0f} < mínimo R$ {piso}")
    if modalidade is not None and modalidade not in regras.modalidades:
        return _descartar(f"modalidade {modalidade} não aceita")
    if modalidade in ("on-site", "hybrid") and regras.cidades and cidade is not None:
        aceitas = {normalizar(c) for c in regras.cidades}
        if normalizar(cidade) not in aceitas:
            return _descartar("presencial/híbrido fora das cidades aceitas")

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
