"""python3 -m muse resumo.json [--saida DIR] [--config X] [--rotulos X] [--termo T] [--json]

Códigos de saída: 0 ok · 1 dados insuficientes · 2 arquivo não encontrado.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .carregar import carregar
from .metricas import calcular
from .slides import montar

CONFIG = Path(__file__).with_name("config.json")


def _md(slides, pulados, pr, st):
    out = [f"# Retrospectiva dos salvos de {st['ano']}\n"]
    for i, s in enumerate(slides, 1):
        out.append(f"## {i}. {s['kicker']}\n\n**{s['titulo']}**\n")
        if s["destaque"] != "":
            out.append(f"Destaque: **{s['destaque']}**\n")
        out.append(f"{s['texto']}\n")
        if s["apoio"]:
            out.append(f"_{s['apoio']}_\n")
        if s["dados"]:
            out.append("| " + " | ".join(["Item", "Valor", "%"][:len(s["dados"][0])]) + " |")
            out.append("|" + "---|" * len(s["dados"][0]))
            out.extend("| " + " | ".join(str(c) for c in l) + " |" for l in s["dados"])
            out.append("")
    if pulados:
        out.append("## Notas de método\n\nSlides que não existiram, e por quê:\n")
        out.extend(f"- {p['slide']}: {p['motivo']}" for p in pulados)
        out.append("")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="muse")
    ap.add_argument("resumo")
    ap.add_argument("--saida", default="saida/muse")
    ap.add_argument("--config")
    ap.add_argument("--rotulos", help="JSON {sinal: rótulo} para renomear temas")
    ap.add_argument("--termo", help="termo escolhido pela pessoa para contar")
    ap.add_argument("--ano", type=int)
    ap.add_argument("--cobertura", help='ex.: "325 de 335"')
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    if not Path(a.resumo).exists():
        print(f"Arquivo não encontrado: {a.resumo}", file=sys.stderr)
        return 2
    cfg = json.loads(Path(a.config or CONFIG).read_text(encoding="utf-8"))
    rot = json.loads(Path(a.rotulos).read_text(encoding="utf-8")) if a.rotulos else None
    posts = carregar(a.resumo)
    if len(posts) < cfg["min_posts"]:
        print(f"Só {len(posts)} posts. É pouco para uma retrospectiva (mínimo {cfg['min_posts']}).", file=sys.stderr)
        return 1
    st = calcular(posts, cfg, rot, a.ano)
    slides, pulados, pr = montar(st, posts, cfg, a.termo, a.cobertura)

    pub = {k: v for k, v in st.items() if not k.startswith("_")}
    pub.update(persona=pr, slides=[s["id"] for s in slides], pulados=pulados)
    out = Path(a.saida); out.mkdir(parents=True, exist_ok=True)
    (out / "stats.json").write_text(json.dumps(pub, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "conteudo.md").write_text(_md(slides, pulados, pr, st), encoding="utf-8")
    (out / "rotulos.json").write_text(json.dumps(
        {t["semente"]: t["rotulo"] for t in st["temas"]}, ensure_ascii=False, indent=2), encoding="utf-8")
    if a.json:
        print(json.dumps(pub, ensure_ascii=False, indent=2))
    else:
        print(f"{len(slides)} slides · persona: {pr['titulo']} · {out}/conteudo.md")
        if st["revisar_temas"]:
            print("Atenção: muitos posts ficaram sem tema claro. Revise os rótulos em rotulos.json e rode de novo com --rotulos.")
    return 0
