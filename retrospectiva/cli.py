"""Linha de comando da Retrospectiva.

    python -m retrospectiva diagnostico "Conversa do WhatsApp com Os Brabos.zip"
    python -m retrospectiva whatsapp "Conversa do WhatsApp com Os Brabos.zip"
    python -m retrospectiva whatsapp chat.txt --mood familia --modo grupo --combinei-com-o-grupo --liberar religiao
    python -m retrospectiva limpar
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


def avisos(retro: dict, arquivo: Path) -> list:
    """Lembretes de ética e privacidade, mostrados a cada geração."""
    av = []
    pessoas = retro.get("pessoas") or 0
    if retro["fonte"] == "whatsapp":
        av.append(f"Esta conversa é de {pessoas} pessoas, não só sua. O resultado tem só números e palavras usadas por "
                  "várias delas, mas na dúvida pergunte ao grupo antes de postar.")
        if retro["modo"] == "grupo":
            av.append("Modo grupo: tem primeiros nomes. Mande só no próprio grupo, nunca em rede social.")
        if retro["mood"] == "trabalho":
            av.append("Grupo de trabalho: confira se nada é confidencial da empresa ou de clientes. "
                      "Não use a retrospectiva para avaliar pessoas.")
        av.append("Se houver menores de idade no grupo, não poste fora dele.")
    elif retro["fonte"] == "contatos":
        av.append("Sua agenda tem dados de outras pessoas. O resultado só tem categorias e estados, nunca nomes ou números.")
    av.append(f"A exportação original ({arquivo.name}) ainda tem tudo, sem filtro. Quando terminar, apague-a. "
              "Para apagar os resultados gerados: python3 -m retrospectiva limpar")
    return av


def limpar(pasta: Path) -> int:
    """Apaga só o que a Retrospectiva gerou (pares .html + .json na pasta de saída)."""
    if not pasta.is_dir():
        print(f"Nada para apagar em {pasta}/.")
        return 0
    apagados = 0
    for h in sorted(pasta.glob("*.html")):
        j = h.with_suffix(".json")
        if "Retrospectiva" not in h.read_text(encoding="utf-8", errors="ignore")[:4000]:
            continue
        h.unlink()
        apagados += 1
        if j.exists():
            j.unlink()
    print(f"{apagados} retrospectiva(s) apagada(s) de {pasta}/.")
    return 0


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
    w.add_argument("--combinei-com-o-grupo", action="store_true",
                   help="obrigatório no modo grupo: você combinou com o grupo antes de usar os nomes")

    i = sub.add_parser("instagram", parents=[comum], help="exportação 'Baixar suas informações' do Instagram (JSON)")
    i.add_argument("--mostrar-contas", action="store_true",
                   help="mostra os @ das contas que você mais salvou (por padrão ficam ocultos: são dados de outras pessoas)")

    sub.add_parser("contatos", parents=[comum], help="agenda de contatos (.vcf ou .csv)")

    d = sub.add_parser("diagnostico", help="entende a conversa do WhatsApp antes de gerar (só agregados)")
    d.add_argument("arquivo", type=Path, help="conversa exportada (.txt ou .zip)")
    d.add_argument("--ano", type=int, help="ano a diagnosticar (padrão: o mais recente)")
    d.add_argument("--json", action="store_true", help="imprime o diagnóstico em JSON")

    lp = sub.add_parser("limpar", help="apaga as retrospectivas geradas na pasta de saída")
    lp.add_argument("--saida", type=Path, default=Path("saida"), help="pasta de saída (padrão: ./saida)")

    a = p.parse_args(argv)
    if a.fonte == "limpar":
        return limpar(a.saida)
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
        if a.json:  # para agentes: sem contagem por categoria sensível
            diag["temas_sensiveis"].pop("por_categoria_pct", None)
        print(json.dumps(diag, ensure_ascii=False, indent=2) if a.json else resumo(diag))
        return 0 if diag["viavel"] else 1

    try:
        politica = gr.Politica.de(a.liberar)
        if a.fonte == "whatsapp":
            from .analise import whatsapp as an
            from .parsers import whatsapp as ps
            if a.modo == "grupo" and not a.combinei_com_o_grupo:
                print("O modo grupo mostra primeiros nomes. A conversa é de todo mundo, então combine com o grupo "
                      "antes e rode de novo com --combinei-com-o-grupo. Para postar em rede social, use o modo vitrine.",
                      file=sys.stderr)
                return 5
            inspecionar_arquivo(a.arquivo)  # recusa arquivos gigantes antes de ler
            msgs = ps.ler(a.arquivo)
            nome = a.nome_grupo or ps.nome_do_arquivo(a.arquivo)
            retro = an.analisar(msgs, mood=a.mood, modo=a.modo, ano=a.ano, nome_grupo=nome, politica=politica)
        elif a.fonte == "instagram":
            from .analise import instagram as an
            from .parsers import instagram as ps
            retro = an.analisar(ps.ler(a.arquivo), ano=a.ano, politica=politica, ocultar_contas=not a.mostrar_contas)
        else:
            from .analise import contatos as an
            from .parsers import contatos as ps
            retro = an.analisar(ps.ler(a.arquivo), ano=a.ano, politica=politica)
    except (ArquivoRecusado, gr.GrupoSensivel) as e:
        print(f"Não vamos gerar: {e}", file=sys.stderr)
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
                          "modo": retro["modo"], "ano": retro["ano"], "guardrails": retro["guardrails"],
                          "avisos": avisos(retro, a.arquivo)},
                         ensure_ascii=False, indent=2))
    else:
        print(_resumo(retro))
        print(f"\nPronto: {arqs['html']}")
        print("\nAntes de postar:", file=sys.stderr)
        for av in avisos(retro, a.arquivo):
            print(f"  ! {av}", file=sys.stderr)
    if a.abrir:
        webbrowser.open(arqs["html"].resolve().as_uri())
    return 0
