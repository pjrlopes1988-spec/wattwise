"""Política de privacidade e termos, publicados em /privacidade e /termos (D-084).

Os dados de identificação do responsável não estão no código: vêm de variáveis do alojamento
(WATTWISE_RESPONSAVEL, WATTWISE_EMAIL_PRIVACIDADE, WATTWISE_EMAIL_FORNECEDOR[_ONDE]).
Enquanto WATTWISE_LEGAL_REVISTO != "1", a página mostra que é uma versão em revisão.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

PASTA = Path(__file__).parent
FALTA = "[por preencher]"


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
            while i < len(linhas) and linhas[i].strip() and not linhas[i].startswith(("#", "|", "- ")):
                par.append(linhas[i].strip())
                i += 1
            out.append(f"<p>{_inline(' '.join(par))}</p>")
    return "\n".join(out)


ESTILO = """body{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#111827;background:#F3F4F6;margin:0}
main{max-width:760px;margin:0 auto;padding:28px 20px 60px;background:#fff;line-height:1.6;font-size:15px}
h1{font-size:26px;line-height:1.25;margin:8px 0 4px}h2{font-size:18px;margin-top:28px}
table{border-collapse:collapse;width:100%;font-size:13.5px;margin:12px 0}th,td{border:1px solid #E5E7EB;padding:8px;text-align:left;vertical-align:top}
th{background:#F9FAFB}a{color:#1D4ED8}.aviso{background:#FEF3C7;color:#78350F;padding:10px 12px;border-radius:10px;font-size:13.5px}
nav{display:flex;gap:16px;font-size:14px;margin-bottom:12px}nav a{text-decoration:none}"""


def pagina(nome: str, env: dict[str, str]) -> str:
    md = (PASTA / f"{nome}.md").read_text(encoding="utf-8")
    valores = {
        "RESPONSAVEL": env.get("WATTWISE_RESPONSAVEL") or FALTA,
        "EMAIL": env.get("WATTWISE_EMAIL_PRIVACIDADE") or FALTA,
        "EMAIL_FORNECEDOR": env.get("WATTWISE_EMAIL_FORNECEDOR") or "Fornecedor de envio de emails (ainda não ativo)",
        "EMAIL_FORNECEDOR_ONDE": env.get("WATTWISE_EMAIL_FORNECEDOR_ONDE") or "a indicar quando for ativado",
    }
    for k, v in valores.items():
        md = md.replace("{{" + k + "}}", v)
    titulo = md.splitlines()[0].lstrip("# ").strip()
    aviso = "" if env.get("WATTWISE_LEGAL_REVISTO") == "1" else \
        '<p class="aviso">Versão provisória, em revisão jurídica.</p>'
    return (f'<!DOCTYPE html><html lang="pt-PT"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(titulo)}</title>'
            f"<style>{ESTILO}</style></head><body><main>"
            f'<nav><a href="/">← Wattwise</a><a href="/privacidade">Privacidade</a><a href="/termos">Termos</a></nav>'
            f"{aviso}{para_html(md)}</main></body></html>")
