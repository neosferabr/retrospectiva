"""HTML final: stories verticais, um por tela, sem dependências e sem rede. Roda offline."""
from __future__ import annotations

from html import escape

CORES = [("#5A3CF0", "#fff"), ("#FF2E93", "#fff"), ("#FFE600", "#1C1A24"), ("#0E9F6E", "#fff"), ("#1C1A24", "#fff"), ("#FF7A1A", "#1C1A24")]

CSS = """
*{box-sizing:border-box}html{scroll-snap-type:y mandatory}body{margin:0;font:18px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;background:#111}
.s{min-height:100svh;scroll-snap-align:start;display:flex;flex-direction:column;justify-content:center;gap:14px;padding:8vh max(24px,calc(50vw - 230px))}
.k{font:600 13px ui-monospace,Menlo,monospace;letter-spacing:.1em;text-transform:uppercase;opacity:.8}
.n{font-size:clamp(64px,22vw,140px);font-weight:800;letter-spacing:-.05em;line-height:.95;word-break:break-word}
h2{margin:0;font-size:clamp(28px,7vw,40px);line-height:1.05;letter-spacing:-.02em}
p{margin:0}.ap{opacity:.8;font-size:15px}
.r{display:grid;grid-template-columns:1fr auto;gap:4px 12px;font-size:16px;margin-top:6px}.r b{font-weight:600}
.b{grid-column:1/-1;height:6px;border-radius:3px;background:currentColor;opacity:.25;margin-bottom:6px}
.dica{position:fixed;bottom:10px;right:14px;font:12px ui-monospace,monospace;color:#999}
"""


def _dados(linhas):
    if not linhas:
        return ""
    nums = [l[1] for l in linhas if isinstance(l[1], (int, float))]
    mx = max(nums) if nums else 0
    out = ['<div class="r">']
    for l in linhas[:10]:
        extra = f" · {escape(str(l[2]))}" if len(l) > 2 else ""
        out.append(f"<span>{escape(str(l[0]))}</span><b>{escape(str(l[1]))}{extra}</b>")
        if mx and isinstance(l[1], (int, float)):
            out.append(f'<span class="b" style="width:{100 * l[1] / mx:.0f}%;opacity:.35"></span>')
    out.append("</div>")
    return "".join(out)


def html(slides, ano) -> str:
    partes = []
    for i, s in enumerate(slides):
        bg, fg = CORES[i % len(CORES)]
        partes.append(
            f'<section class="s" style="background:{bg};color:{fg}">'
            f'<div class="k">{escape(s["kicker"])}</div>'
            + (f'<div class="n">{escape(str(s["destaque"]))}</div>' if s["destaque"] != "" else "")
            + f'<h2>{escape(s["titulo"])}</h2><p>{escape(s["texto"])}</p>'
            + _dados(s["dados"])
            + (f'<p class="ap">{escape(s["apoio"])}</p>' if s["apoio"] else "")
            + "</section>"
        )
    return (f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Seus salvos de {escape(str(ano))}</title><style>{CSS}</style><body>{''.join(partes)}"
            '<div class="dica">role ↓</div></body></html>')
