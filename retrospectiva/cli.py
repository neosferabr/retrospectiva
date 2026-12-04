"""Linha de comando da Retrospectiva.

    python -m retrospectiva diagnostico "Conversa do WhatsApp com Os Brabos.zip"
    python -m retrospectiva whatsapp "Conversa do WhatsApp com Os Brabos.zip"
    python -m retrospectiva whatsapp chat.txt --mood familia --modo grupo --liberar religiao
    python -m retrospectiva instagram instagram-seunome-2026.zip
    python -m retrospectiva contatos contatos.vcf

Tudo roda no seu computador. O resultado fica na pasta ./saida.
"""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from pathlib import Path

from . import __version__
from . import guardrails as gr
from .render import gravar


def _resumo(retro: dict) -> str:
    """O que é seguro mostrar no terminal (e para o Claude): só agregados."""
    g = retro["guardrails"]
    slots = [s["id"] for s in retro["slots"] if s.get("ok")]
    pulados = [f"{s['id']} ({s.get('motivo', 'sem dados')})" for s in retro["slots"] if not s.get("ok")]
    perfil = next((s for s in retro["slots"] if s["id"] == "personalidade"), {})
    linhas = [
        f"Fonte: {retro['fonte']} · mood: {retro['mood']} · modo: {retro['modo']} · ano: {retro['ano']}",
        f"Stories: {len(slots)} ({', '.join(slots)})",
        f"Perfil: {perfil.get('nome', '—')}",
        f"Guardrails: {g['mensagens_analisadas']} analisadas · {g['mensagens_fora_dos_tops']} fora dos tops · "
        f"{g['dados_pessoais_removidos']} dados pessoais removidos · {g['nomes_protegidos']} nomes protegidos",
    ]
    if pulados:
        linhas.append(f"Pulados: {', '.join(pulados)}")
    return "\n".join(linhas)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="retrospectiva", description="Seu ano em 7 stories, gerado no seu computador.")
    p.add_argument("--version", action="version", version=f"retrospectiva {__version__}")
    sub = p.add_subparsers(dest="fonte", required=True)

    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("arquivo", type=Path, help="arquivo exportado (.txt, .zip, .json, .vcf ou .csv)")
    comum.add_argument("--ano", type=int, help="ano da retrospectiva (padrão: o mais recente)")
    comum.add_argument("--saida", type=Path, default=Path("saida"), help="pasta de saída (padrão: ./saida)")
    comum.add_argument("--nome-arquivo", default=None, help="nome do arquivo gerado, sem extensão")
    comum.add_argument("--liberar", action="append", default=[], metavar="CATEGORIA",
                       help="libera uma categoria opcional: religiao ou alcool (pode repetir)")
    comum.add_argument("--abrir", action="store_true", help="abre o resultado no navegador")
    comum.add_argument("--json", action="store_true", help="imprime o resumo em JSON (para automações)")

    w = sub.add_parser("whatsapp", parents=[comum], help="conversa exportada do WhatsApp")
    w.add_argument("--mood", choices=["familia", "galera", "trabalho", "dupla", "comunidade"],
                   help="tom da retrospectiva (padrão: detectado automaticamente)")
    w.add_argument("--modo", choices=["vitrine", "grupo"], default="vitrine",
                   help="vitrine: sem nomes, para postar · grupo: com primeiros nomes, para mandar no próprio grupo")
    w.add_argument("--nome-grupo", help="nome do grupo (aparece só no modo grupo)")

    i = sub.add_parser("instagram", parents=[comum], help="exportação 'Baixar suas informações' do Instagram (JSON)")
    i.add_argument("--ocultar-contas", action="store_true", help="não mostra os @ das contas mais salvas")

    sub.add_parser("contatos", parents=[comum], help="agenda de contatos (.vcf ou .csv)")

    d = sub.add_parser("diagnostico", help="entende a conversa do WhatsApp antes de gerar (só agregados)")
    d.add_argument("arquivo", type=Path, help="conversa exportada (.txt ou .zip)")
    d.add_argument("--ano", type=int, help="ano a diagnosticar (padrão: o mais recente)")
    d.add_argument("--json", action="store_true", help="imprime o diagnóstico em JSON")

    a = p.parse_args(argv)
    if not a.arquivo.exists():
        print(f"Arquivo não encontrado: {a.arquivo}", file=sys.stderr)
        return 2

    from .diagnostico import ArquivoRecusado, diagnosticar_whatsapp, inspecionar_arquivo, resumo
    if a.fonte == "diagnostico":
        try:
            diag = diagnosticar_whatsapp(a.arquivo, ano=a.ano)
        except ArquivoRecusado as e:
            print(f"Arquivo recusado: {e}", file=sys.stderr)
            return 4
        print(json.dumps(diag, ensure_ascii=False, indent=2) if a.json else resumo(diag))
        return 0 if diag["viavel"] else 1

    try:
        politica = gr.Politica.de(a.liberar)
        if a.fonte == "whatsapp":
            from .analise import whatsapp as an
            from .parsers import whatsapp as ps
            inspecionar_arquivo(a.arquivo)  # recusa arquivos gigantes antes de ler
            msgs = ps.ler(a.arquivo)
            nome = a.nome_grupo or ps.nome_do_arquivo(a.arquivo)
            retro = an.analisar(msgs, mood=a.mood, modo=a.modo, ano=a.ano, nome_grupo=nome, politica=politica)
        elif a.fonte == "instagram":
            from .analise import instagram as an
            from .parsers import instagram as ps
            retro = an.analisar(ps.ler(a.arquivo), ano=a.ano, politica=politica, ocultar_contas=a.ocultar_contas)
        else:
            from .analise import contatos as an
            from .parsers import contatos as ps
            retro = an.analisar(ps.ler(a.arquivo), ano=a.ano, politica=politica)
    except ArquivoRecusado as e:
        print(f"Arquivo recusado: {e}", file=sys.stderr)
        return 4
    except gr.VazamentoBloqueado as e:
        print(str(e), file=sys.stderr)
        return 3
    except ValueError as e:
        print(f"Não deu para gerar: {e}", file=sys.stderr)
        return 1

    nome_arq = a.nome_arquivo or f"retrospectiva-{a.fonte}-{retro['mood']}-{retro['ano']}"
    arqs = gravar(retro, a.saida, nome_arq)
    if a.json:
        print(json.dumps({"html": str(arqs["html"]), "json": str(arqs["json"]), "mood": retro["mood"],
                          "modo": retro["modo"], "ano": retro["ano"], "guardrails": retro["guardrails"]},
                         ensure_ascii=False, indent=2))
    else:
        print(_resumo(retro))
        print(f"\nPronto: {arqs['html']}")
    if a.abrir:
        webbrowser.open(arqs["html"].resolve().as_uri())
    return 0
