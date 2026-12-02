"""Currículo em PDF no formato do modelo do usuário (Arial 10, cabeçalho em duas colunas, "Objetivo profissional",
títulos de seção em faixa cinza, margens com respiro). O HTML é impresso pelo Chromium (scripts/pdf.js)."""
from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "scripts" / "pdf.js"

ESTILO = """
@page { size: A4; margin: 18mm 20mm 16mm 20mm; }
body { font-family: Arial, "Liberation Sans", Helvetica, sans-serif; font-size: 10pt; line-height: 1.35; color: #111; }
a { color: #1155cc; text-decoration: underline; }
.cab { display: flex; justify-content: center; align-items: center; margin: 0 0 14px; }
.cab .esq { text-align: center; padding-right: 26px; }
.cab .dir { text-align: center; padding-left: 26px; border-left: 1px solid #111; font-size: 10pt; line-height: 1.55; }
.nome { font-size: 20pt; margin: 0 0 2px; font-weight: 400; }
.links { font-size: 9.5pt; }
.objetivo { text-align: center; margin: 0 0 12px; }
.objetivo .rot { font-size: 8.5pt; letter-spacing: .3px; }
.objetivo .cargo { font-size: 15pt; text-transform: uppercase; }
h2 { background: #e3e3e3; font-size: 9.5pt; font-weight: 700; text-transform: uppercase; margin: 14px 0 8px;
     padding: 2px 4px; break-after: avoid; }
p { margin: 4px 0; text-align: justify; }
ul { margin: 4px 0 6px 0; padding-left: 26px; }
li { margin: 2px 0; text-align: justify; }
.item { break-inside: avoid; }
"""

_UF = re.compile(r"–\s*[A-Z]{2}$|-\s*[A-Z]{2}$")


def _inline(t: str) -> str:
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)


def _link(url: str, rotulo: str) -> str:
    return f'<a href="https://{html.escape(url)}">{rotulo}</a>'


def cabecalho(linha: str) -> dict:
    """Separa a 2ª linha do currículo base ("**Título** — cidade · fone · e-mail · links") em partes."""
    titulo, _, resto = linha.partition(" — ")
    d = {"titulo": titulo.strip("* "), "cidade": "", "fone": "", "email": "", "linkedin": "", "github": "",
         "portfolio": ""}
    for parte in (p.strip() for p in resto.split("·")):
        if "@" in parte:
            d["email"] = parte
        elif "linkedin.com" in parte:
            d["linkedin"] = parte
        elif "github.io" in parte:
            d["portfolio"] = parte
        elif "github.com" in parte:
            d["github"] = parte
        elif re.fullmatch(r"[\d()\s-]+", parte):
            d["fone"] = parte
        elif parte:
            d["cidade"] = parte
    return d


def curriculo_html(cv_md: str, objetivo: str | None = None) -> str:
    linhas = cv_md.splitlines()
    nome = linhas[0].lstrip("# ").strip()
    c = cabecalho(linhas[1] if len(linhas) > 1 else "")
    links = " | ".join(x for x in (
        _link(c["linkedin"], "LinkedIn") if c["linkedin"] else "",
        _link(c["github"], "GitHub") if c["github"] else "",
        _link(c["portfolio"], "Portfólio") if c["portfolio"] else "") if x)
    email = f'<a href="mailto:{html.escape(c["email"])}">{html.escape(c["email"])}</a>' if c["email"] else ""
    partes = [f'<div class="cab"><div class="esq"><div class="nome">{html.escape(nome)}</div>'
              f'<div class="links">{links}</div></div>'
              f'<div class="dir">{html.escape(c["fone"])}<br>{email}<br>{html.escape(c["cidade"])}</div></div>',
              f'<div class="objetivo"><div class="rot">OBJETIVO PROFISSIONAL</div>'
              f'<div class="cargo">{html.escape(objetivo or c["titulo"])}</div></div>']
    lista = False
    for linha in linhas[2:]:
        s = linha.strip()
        if s.startswith("- "):
            if not lista:
                partes.append("<ul>")
                lista = True
            partes.append(f"<li>{_inline(s[2:])}</li>")
            continue
        if lista:
            partes.append("</ul>")
            lista = False
        if s.startswith("## "):
            partes.append(f"<h2>{_inline(s[3:])}</h2>")
        elif s:
            partes.append(f"<p>{_inline(s)}</p>")
    if lista:
        partes.append("</ul>")
    return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>{ESTILO}</style></head>'
            f'<body>{"".join(partes)}</body></html>')


def gerar_pdf(cv_md: str, destino: Path, objetivo: str | None = None) -> Path:
    """Grava destino (.pdf) e o .html ao lado. Levanta RuntimeError se o Chromium falhar."""
    destino = Path(destino)
    pagina = destino.with_suffix(".html")
    pagina.write_text(curriculo_html(cv_md, objetivo), encoding="utf-8")
    r = subprocess.run(["node", str(SCRIPT), str(pagina), str(destino)], capture_output=True, text=True, timeout=120)
    if r.returncode != 0 or not destino.exists():
        raise RuntimeError(f"PDF não gerado: {(r.stderr or r.stdout).strip()[:200]}")
    return destino
