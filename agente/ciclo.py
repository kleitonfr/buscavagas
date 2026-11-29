"""CLI do ciclo: python -m agente.ciclo preparar|pontuar|resumo [--trabalho trabalho] [--config config] [--enviar]

Os dois passos determinísticos do ciclo (preparar já busca na Gupy e no LinkedIn). O Claude faz a leitura
das vistas (Notion), a análise de cada vaga e a escrita das linhas no Notion (ver roteiros/ciclo.md).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from agente.analise import ErroAnalise, carregar_analise
from agente.config import Perfil, Regras, carregar_perfil, carregar_regras
from agente.fontes import apify, gupy, linkedin
from agente.nota import Resultado, filtro_previo, pontuar
from agente.painel import para_propriedades
from agente.telegram import enviar_do_ambiente, montar_resumo
from agente.vaga import Vaga, deduplicar, nome_arquivo

FUSO = ZoneInfo("America/Sao_Paulo")
CONTAGEM_POR_DECISAO = {"fila_automatica": "fila_automatica", "envie_voce": "envie_voce", "descartar": "descartadas"}


def _ler_json(caminho: Path, padrao):
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else padrao


def _escrever_json(caminho: Path, dados) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def preparar(trabalho: Path, regras: Regras, hoje: date, buscar_linkedin=linkedin.buscar,
             buscar_gupy=gupy.buscar) -> dict:
    trabalho = Path(trabalho)
    vistas = set(_ler_json(trabalho / "vistas.json", []))
    falhas: list[str] = []

    caminho_gupy = trabalho / "brutos" / "gupy.json"
    if not caminho_gupy.exists():
        itens, gfalhas = buscar_gupy(regras, vistas)
        falhas += gfalhas
        if itens or not gfalhas:
            _escrever_json(caminho_gupy, itens)
    vagas_gupy = gupy.carregar_gupy(caminho_gupy) if caminho_gupy.exists() else []
    corte = hoje - timedelta(days=regras.max_dias_publicacao)
    vagas_gupy = [v for v in vagas_gupy if not (v.publicada_em and date.fromisoformat(v.publicada_em) < corte)]

    termos = list(dict.fromkeys(t for lista in regras.termos_busca.values() for t in lista))
    lvagas, lfalhas = buscar_linkedin(termos, regras.linkedin_local, vistas,
                                      max_detalhes=regras.max_analises_por_ciclo)
    falhas += lfalhas

    unicas = deduplicar(vagas_gupy + lvagas, vistas)
    # Pré-filtro: descarta, sem gastar análise, o que os dados da vaga já reprovam.
    aprovadas, pre_descartadas = [], []
    for v in unicas:
        motivo = filtro_previo(v, regras)
        if motivo:
            pre_descartadas.append({**v.para_dict(), "chave": v.chave(), "motivo": motivo})
        else:
            aprovadas.append(v)
    # Com data primeiro, mais recentes antes; sem data por último.
    ordenadas = sorted(aprovadas, key=lambda v: (v.publicada_em is not None, v.publicada_em or ""), reverse=True)
    novas, excedentes = ordenadas[:regras.max_analises_por_ciclo], ordenadas[regras.max_analises_por_ciclo:]

    _escrever_json(trabalho / "novas.json", [
        {**v.para_dict(), "chave": v.chave(), "arquivo": nome_arquivo(v.chave()) + ".json"} for v in novas])
    _escrever_json(trabalho / "pre_descartadas.json", pre_descartadas)
    _escrever_json(trabalho / "falhas.json", {"falhas": falhas, "adiadas": len(excedentes),
                                               "pre_descartadas": len(pre_descartadas)})
    return {"novas": len(novas), "adiadas": len(excedentes), "pre_descartadas": len(pre_descartadas),
            "vistas": len(vistas), "falhas": falhas}


def pontuar_todas(trabalho: Path, perfil: Perfil, regras: Regras, hoje: date) -> dict:
    trabalho = Path(trabalho)
    brutas = _ler_json(trabalho / "novas.json", [])
    adiadas = _ler_json(trabalho / "falhas.json", {}).get("adiadas", 0)
    contagens = {"novas": len(brutas), "fila_automatica": 0, "envie_voce": 0,
                 "descartadas": 0, "erros": 0, "adiadas": adiadas, "pre_descartadas": 0}
    resultados = []
    for d in brutas:
        vaga = Vaga.de_dict(d)
        chave = d.get("chave") or vaga.chave()
        caminho = trabalho / "analises" / (d.get("arquivo") or f"{nome_arquivo(chave)}.json")
        if not caminho.exists():
            # Sem análise (limite de uso, conector fora): não grava linha, a vaga volta no próximo ciclo.
            contagens["adiadas"] += 1
            continue
        try:
            analise = carregar_analise(caminho, perfil)
            resultado = pontuar(vaga, analise, regras)
            props = para_propriedades(vaga, analise, resultado, hoje)
            contagens[CONTAGEM_POR_DECISAO[resultado.decisao]] += 1
        except ErroAnalise as e:
            props = para_propriedades(vaga, None, None, hoje, erro=str(e))
            contagens["erros"] += 1
        except Exception as e:  # rede de segurança: uma vaga ruim não derruba o ciclo
            props = para_propriedades(vaga, None, None, hoje, erro=f"erro inesperado: {type(e).__name__}: {e}")
            contagens["erros"] += 1
        resultados.append({"chave": chave, "propriedades": props})
    # Vagas barradas no pré-filtro também vão ao painel (auditoria e memória de "vistas").
    for d in _ler_json(trabalho / "pre_descartadas.json", []):
        vaga = Vaga.de_dict(d)
        chave = d.get("chave") or vaga.chave()
        resultado = Resultado(0, "descartar", f"pré-filtro: {d['motivo']}")
        resultados.append({"chave": chave, "propriedades": para_propriedades(vaga, None, resultado, hoje)})
        contagens["descartadas"] += 1
        contagens["pre_descartadas"] += 1
    _escrever_json(trabalho / "resultados.json", resultados)
    _escrever_json(trabalho / "contagens.json", contagens)
    return contagens


def main(argv: list[str] | None = None) -> int:
    # Console do Windows pode ser cp1252: emoji no resumo quebraria a impressão.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="python -m agente.ciclo")
    p.add_argument("comando", choices=["preparar", "pontuar", "resumo"])
    p.add_argument("--trabalho", default="trabalho")
    p.add_argument("--config", default="config")
    p.add_argument("--enviar", action="store_true", help="(resumo) envia pelo Telegram")
    args = p.parse_args(argv)

    agora = datetime.now(FUSO)
    hoje = agora.date()
    trabalho = Path(args.trabalho)
    config = Path(args.config)
    if args.comando == "preparar":
        regras = carregar_regras(config / "regras.yaml")
        do_linkedin = apify.escolher(regras, agora, os.environ)
        resumo = preparar(trabalho, regras, hoje, buscar_linkedin=do_linkedin)
        print(json.dumps(resumo, ensure_ascii=False))
    elif args.comando == "pontuar":
        regras = carregar_regras(config / "regras.yaml")
        perfil = carregar_perfil(config / "perfil.yaml")
        print(json.dumps(pontuar_todas(trabalho, perfil, regras, hoje), ensure_ascii=False))
    else:
        contagens = _ler_json(trabalho / "contagens.json", {})
        falhas = _ler_json(trabalho / "falhas.json", {}).get("falhas", [])
        texto = montar_resumo(contagens, agora, falhas)
        print(texto)
        if args.enviar:
            enviar_do_ambiente(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
