"""Gera o HTML final: um arquivo único, sem servidor, que roda em qualquer navegador."""

from __future__ import annotations

import json
from pathlib import Path

TEMPLATE = Path(__file__).parent / "template.html"


def html(retro: dict) -> str:
    dados = json.dumps(retro, ensure_ascii=False, separators=(",", ":"))
    dados = dados.replace("</", "<\\/").replace("<!--", "<\\!--")  # não deixa nada fechar o <script>
    return TEMPLATE.read_text(encoding="utf-8").replace("/*__RETRO__*/null", dados, 1)


def gravar(retro: dict, pasta: Path, nome: str = "retrospectiva") -> dict:
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    arq_html = pasta / f"{nome}.html"
    arq_json = pasta / f"{nome}.json"
    arq_html.write_text(html(retro), encoding="utf-8")
    arq_json.write_text(json.dumps(retro, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"html": arq_html, "json": arq_json}
