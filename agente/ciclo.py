"""CLI do ciclo: python -m agente.ciclo preparar|pontuar|gravar|resumo [--trabalho trabalho] [--config config] [--enviar]

Passos determinísticos do ciclo: preparar lê as vistas no Notion e busca na Gupy e no LinkedIn; pontuar
calcula as notas; gravar cria as linhas no Notion; resumo avisa pelo Telegram. O Claude só analisa cada
vaga (ver roteiros/ciclo.md).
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
from agente.material import ErroMaterial, blocos_do_material, carregar_material, montar_curriculo
from agente.notion import Cliente, ErroNotion
from agente.pdf import gerar_pdf
from agente.painel import para_propriedades
from agente.telegram import enviar_do_ambiente, montar_resumo
from agente.vaga import Vaga, deduplicar, nome_arquivo, normalizar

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
    candidatas = []  # "Envie você" que podem receber material (etapa 3)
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
            if resultado.decisao == "envie_voce" and resultado.nota >= regras.material_nota_minima:
                candidatas.append({"chave": chave, "arquivo": caminho.name, "titulo": vaga.titulo,
                                   "empresa": vaga.empresa, "frente": analise.frente, "nota": resultado.nota})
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
    candidatas.sort(key=lambda c: -c["nota"])
    _escrever_json(trabalho / "material_pendente.json", candidatas[:max(regras.material_max, 0)])
    _escrever_json(trabalho / "contagens.json", contagens)
    return contagens


def _nome_pdf(pasta: Path, nome: str, empresa: str) -> Path:
    """Kleiton_Ferreira_Curriculo_<Empresa>.pdf; com _2, _3… se a mesma empresa tiver outra vaga no ciclo."""
    def parte(texto: str) -> str:
        return "_".join(w.capitalize() for w in normalizar(texto).split()[:4]) or "Vaga"
    base = f"{parte(nome)}_Curriculo_{parte(empresa)}"
    caminho, n = pasta / f"{base}.pdf", 2
    while caminho.exists():
        caminho, n = pasta / f"{base}_{n}.pdf", n + 1
    return caminho


def preparar_material(trabalho: Path, perfil: Perfil, curriculos: Path) -> dict:
    """Valida trabalho/material/<arquivo> de cada vaga pendente e anexa os blocos em resultados.json."""
    trabalho = Path(trabalho)
    pendentes = _ler_json(trabalho / "material_pendente.json", [])
    bases = {p.stem: p.read_text(encoding="utf-8") for p in Path(curriculos).glob("*.md")}
    resultados = _ler_json(trabalho / "resultados.json", [])
    por_chave = {r["chave"]: r for r in resultados}
    prontos, sem_arquivo, invalidos, sem_pdf = 0, [], [], []
    for c in pendentes:
        caminho = trabalho / "material" / c["arquivo"]
        if not caminho.exists():
            sem_arquivo.append(c["arquivo"])
            continue
        try:
            analise = carregar_analise(trabalho / "analises" / c["arquivo"], perfil)
            m = carregar_material(caminho, bases, analise)
            cv = montar_curriculo(bases[m.base], m)
        except (ErroMaterial, ErroAnalise) as e:
            invalidos.append(f"{c['arquivo']}: {e}")
            por_chave[c["chave"]].pop("filhos", None)
            continue
        stem = Path(c["arquivo"]).stem
        (trabalho / "material" / f"{stem}.md").write_text(cv, encoding="utf-8")
        por_chave[c["chave"]]["filhos"] = blocos_do_material(m, cv)
        por_chave[c["chave"]]["propriedades"]["Apresentação"] = m.apresentacao
        try:
            pdf = gerar_pdf(cv, _nome_pdf(trabalho / "material", perfil.nome, c.get("empresa", "")), m.objetivo or None)
            por_chave[c["chave"]]["pdf"] = str(pdf)
        except Exception as e:  # sem PDF a página ainda leva o texto do currículo
            sem_pdf.append(f"{c['arquivo']}: {e}")
        prontos += 1
    _escrever_json(trabalho / "resultados.json", resultados)
    return {"pendentes": len(pendentes), "prontos": prontos, "sem_arquivo": sem_arquivo, "invalidos": invalidos,
            "sem_pdf": sem_pdf}


def ler_vistas(trabalho: Path, regras: Regras, hoje: date, cliente: Cliente) -> int:
    """Grava trabalho/vistas.json com Chave e ID fonte das linhas recentes do Notion. Devolve as linhas lidas."""
    desde = hoje - timedelta(days=regras.max_dias_publicacao)
    valores, linhas = cliente.ler_vistas(regras.notion_data_source_id, desde)
    _escrever_json(Path(trabalho) / "vistas.json", valores)
    return linhas


def gravar(trabalho: Path, regras: Regras, cliente: Cliente, hoje: date | None = None) -> dict:
    """Cria no Notion as linhas de resultados.json. Rodar de novo não duplica: pula as já gravadas."""
    trabalho = Path(trabalho)
    resultados = _ler_json(trabalho / "resultados.json", [])
    caminho = trabalho / "gravadas.json"
    ja = set(_ler_json(caminho, []))
    antes = len(ja)

    def registrar(_chave: str) -> None:
        _escrever_json(caminho, sorted(ja))

    # Currículo em PDF: sobe o arquivo e preenche a coluna "Currículo". Falha no upload não impede a linha
    # (a página ainda leva o texto do currículo); vira aviso.
    avisos = []
    for item in resultados:
        if item.get("pdf") and item["chave"] not in ja:
            try:
                fid = cliente.enviar_arquivo(Path(item["pdf"]))
            except (ErroNotion, OSError) as e:
                avisos.append(f"{item['chave']}: PDF não anexado ({e})")
                continue
            item["propriedades"]["Currículo"] = {"id": fid, "name": Path(item["pdf"]).name}
    criadas, erros = cliente.criar_linhas(regras.notion_data_source_id, resultados, ja, registrar)
    # Limpeza: vagas abertas antigas e não enviadas viram "Descartada". Falha aqui não derruba o ciclo.
    antigas = 0
    if regras.limpeza_dias > 0 and hoje is not None and not erros:
        try:
            antigas = cliente.descartar_antigas(
                regras.notion_data_source_id, hoje - timedelta(days=regras.limpeza_dias),
                f"vaga antiga (encontrada há mais de {regras.limpeza_dias} dias, não enviada)")
        except ErroNotion as e:
            avisos.append(f"limpeza de vagas antigas falhou ({e})")
    return {"resultados": len(resultados), "criadas": criadas, "ja_gravadas": antes,
            "faltam": len(resultados) - len(ja), "erros": erros, "avisos": avisos, "antigas_descartadas": antigas}


def main(argv: list[str] | None = None) -> int:
    # Console do Windows pode ser cp1252: emoji no resumo quebraria a impressão.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="python -m agente.ciclo")
    p.add_argument("comando", choices=["preparar", "pontuar", "material", "gravar", "resumo"])
    p.add_argument("--trabalho", default="trabalho")
    p.add_argument("--config", default="config")
    p.add_argument("--curriculos", default="curriculos")
    p.add_argument("--enviar", action="store_true", help="(resumo) envia pelo Telegram")
    args = p.parse_args(argv)

    agora = datetime.now(FUSO)
    hoje = agora.date()
    trabalho = Path(args.trabalho)
    config = Path(args.config)
    if args.comando == "preparar":
        regras = carregar_regras(config / "regras.yaml")
        try:
            linhas = ler_vistas(trabalho, regras, hoje, Cliente(os.environ.get("NOTION_TOKEN", "")))
        except ErroNotion as e:
            print(f"ERRO notion (vistas): {e}")
            return 2
        do_linkedin = apify.escolher(regras, agora, os.environ)
        resumo = preparar(trabalho, regras, hoje, buscar_linkedin=do_linkedin)
        print(json.dumps({"linhas_notion": linhas, **resumo}, ensure_ascii=False))
    elif args.comando == "material":
        perfil = carregar_perfil(config / "perfil.yaml")
        print(json.dumps(preparar_material(trabalho, perfil, Path(args.curriculos)), ensure_ascii=False))
    elif args.comando == "gravar":
        regras = carregar_regras(config / "regras.yaml")
        try:
            r = gravar(trabalho, regras, Cliente(os.environ.get("NOTION_TOKEN", "")), hoje)
        except ErroNotion as e:
            print(f"ERRO notion (gravar): {e}")
            return 2
        print(json.dumps(r, ensure_ascii=False))
        if r["erros"]:
            return 2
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
