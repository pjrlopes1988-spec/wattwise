"""Política de privacidade e termos, publicados em /privacidade e /termos (D-084).

Responsável por defeito: Paulo Lopes, NIF 241693020 (D-087). As variáveis do alojamento WATTWISE_RESPONSAVEL,
WATTWISE_NIF e WATTWISE_MORADA substituem-nos; o email vem de WATTWISE_EMAIL_PRIVACIDADE.
Enquanto WATTWISE_LEGAL_REVISTO != "1", a página mostra que é uma versão em revisão.
"""

from __future__ import annotations

import html
import re
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).parent
FALTA = "[por preencher]"
# Responsável pelo serviço (dados públicos de identificação, indicados pelo Paulo a 23/12/2026); o alojamento pode mudá-los
RESPONSAVEL = "Paulo Lopes"
NIF = "241693020"


def _inline(t: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\b(www\.[a-z0-9.-]+\.[a-z]{2,})", r'<a href="https://\1" rel="noopener">\1</a>', t)
    t = re.sub(r"(?<![\w/])([\w.+-]+@[\w-]+(?:\.[\w-]+)+)", r'<a href="mailto:\1">\1</a>', t)
    return t


def para_html(md: str) -> str:
    """Markdown simples (títulos, parágrafos, listas, tabelas, negrito) → HTML. Só para os nossos textos."""
    out: list[str] = []
    linhas = md.strip().splitlines()
    i = 0
    while i < len(linhas):
        ln = linhas[i].rstrip()
        if not ln:
            i += 1
        elif ln.startswith("@email ") or ln.startswith("@site "):
            tipo, valor = ln.split(" ", 1)
            valor = valor.strip()
            if tipo == "@site" and valor.startswith("http"):
                ligacao = f'<a href="{html.escape(valor)}">{html.escape(valor)}</a>'
            else:
                ligacao = _inline(valor)
            out.append(f'<p class="contacto">{ICONES[tipo[1:]]}{ligacao}</p>')
            i += 1
        elif ln.startswith("#"):
            n = len(ln) - len(ln.lstrip("#"))
            out.append(f"<h{n}>{_inline(ln[n:].strip())}</h{n}>")
            i += 1
        elif ln.startswith("|"):
            bloco = []
            while i < len(linhas) and linhas[i].startswith("|"):
                bloco.append([c.strip() for c in linhas[i].strip().strip("|").split("|")])
                i += 1
            cab, corpo = bloco[0], [r for r in bloco[1:] if not all(set(c) <= set("-: ") for c in r)]
            out.append("<table><thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in cab) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in corpo)
                       + "</tbody></table>")
        elif ln.startswith("- "):
            itens = []
            while i < len(linhas) and (linhas[i].startswith("- ") or linhas[i].startswith("  ")):
                if linhas[i].startswith("- "):
                    itens.append(linhas[i][2:].strip())
                else:
                    itens[-1] += " " + linhas[i].strip()
                i += 1
            out.append("<ul>" + "".join(f"<li>{_inline(x)}</li>" for x in itens) + "</ul>")
        else:
            par = []
            while i < len(linhas) and linhas[i].strip() and not linhas[i].startswith(("#", "|", "- ", "@email ", "@site ")):
                par.append(linhas[i].strip())
                i += 1
            out.append(f"<p>{_inline(' '.join(par))}</p>")
    return "\n".join(out)


_SVG = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
ICONES = {
    "email": _SVG + '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    "site": _SVG + '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>',
}

SETA = _SVG.replace('width="16" height="16"', 'width="18" height="18"') + '<path d="M19 12H5M12 19l-7-7 7-7"/></svg>'

# Marca (D-088): as mesmas barras do ícone da app (mobile/src/componentes/base.tsx, Logo)
_BARRAS = "".join(f'<rect x="{x}" y="{y}" width="2.6" height="{17.5 - y:g}" rx=".8" fill="#CCFF33" opacity="{o:g}"/>'
                  for x, y, o in ((3.5, 4.5, 1), (7.1, 10.5, 1), (10.7, 7.5, .55), (14.3, 10.5, 1), (17.9, 4.5, 1)))
MARCA = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="30" height="30" aria-hidden="true">'
         '<rect width="24" height="24" rx="5.3" fill="#0E1116"/><g transform="translate(12 12) scale(.93) translate(-12 -12.2)">'
         + _BARRAS + '<rect x="3.5" y="19.1" width="17" height=".8" rx=".4" fill="#CCFF33" opacity=".35"/></g></svg>')
FAVICON = "data:image/svg+xml," + MARCA.replace('"', "'").replace("#", "%23").replace("<", "%3C").replace(">", "%3E")

ESTILO = """:root{color-scheme:dark}
body{margin:0;background:#111418;color:#C9CED6;font-family:Inter,-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}
main{max-width:720px;margin:0 auto;padding:28px 24px 72px;line-height:1.6;font-size:16px}
.marca{display:flex;align-items:center;gap:10px;color:#FFFFFF;font-weight:800;font-size:20px;letter-spacing:-.4px;text-decoration:none;margin-top:4px}.marca b{color:#CCFF33}
.voltar{display:inline-flex;align-items:center;gap:8px;color:#F3F4F6;text-decoration:none;font-weight:600;font-size:15px;margin:12px 0 28px}
h1{color:#FFFFFF;font-size:30px;line-height:1.2;margin:0 0 8px;letter-spacing:-.5px}
h1+p{color:#8B939E;margin-top:0}
h2{color:#FFFFFF;font-size:21px;margin:40px 0 12px}
h3{color:#FFFFFF;font-size:16.5px;margin:24px 0 6px}
p{margin:10px 0}strong{color:#FFFFFF}
ul{padding-left:22px;margin:8px 0}li{margin:5px 0}li::marker{color:#C6F432}
a{color:#C6F432;text-decoration:none}a:hover{text-decoration:underline}
.contacto{display:flex;align-items:center;gap:10px;margin:8px 0;color:#8B939E}
.aviso{background:#3A2F0B;color:#FDE68A;padding:10px 14px;border-radius:12px;font-size:14px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:12px 0}th,td{border:1px solid #2A3038;padding:8px;text-align:left;vertical-align:top}
footer{margin-top:48px;padding-top:20px;border-top:1px solid #2A3038;font-size:14px;color:#8B939E;display:flex;gap:18px;flex-wrap:wrap}"""


def pagina(nome: str, env: dict[str, str]) -> str:
    md = (PASTA / f"{nome}.md").read_text(encoding="utf-8")
    valores = {
        "RESPONSAVEL": env.get("WATTWISE_RESPONSAVEL") or RESPONSAVEL,
        "IDENTIFICACAO": ", ".join(x for x in (env.get("WATTWISE_RESPONSAVEL") or RESPONSAVEL,
                                                f"NIF {env.get('WATTWISE_NIF') or NIF}", env.get("WATTWISE_MORADA")) if x),
        "EMAIL": env.get("WATTWISE_EMAIL_PRIVACIDADE") or FALTA,
    }
    for k, v in valores.items():
        md = md.replace("{{" + k + "}}", v)
    titulo = md.splitlines()[0].lstrip("# ").strip()
    aviso = "" if env.get("WATTWISE_LEGAL_REVISTO") == "1" else \
        '<p class="aviso">Versão provisória, em revisão jurídica.</p>'
    return (f'<!DOCTYPE html><html lang="pt-PT"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(titulo)}</title>'
            f'<link rel="icon" href="{FAVICON}">'
            f"<style>{ESTILO}</style></head><body><main>"
            f'<a class="marca" href="/">{MARCA}<span>watt<b>wise</b></span></a>'
            f'<a class="voltar" href="/">{SETA}Voltar à Wattwise</a>'
            f"{aviso}{para_html(md)}"
            f'<footer><span>© {datetime.now().year} Wattwise</span><a href="/privacidade">Política de privacidade</a>'
            f'<a href="/termos">Termos de utilização</a></footer></main></body></html>')
