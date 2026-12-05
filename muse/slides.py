"""Contrato dos slides: cada slide tem uma condição para existir; sem ela, é pulado com o motivo.

Os textos usam só números do `stats` e os rótulos que vieram dos dados da pessoa.
Nenhum assunto, ferramenta ou profissão é presumido.
"""
from __future__ import annotations

from . import sinais as S

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
FAIXAS = [("madrugada", 0, 5), ("manhã", 6, 11), ("tarde", 12, 17), ("noite", 18, 23)]


def f(n):
    return f"{n:,}".replace(",", ".")


def nome_mes(k):
    return f"{MESES[int(k[5:7]) - 1]} de {k[:4]}"


def plural(formato):
    return formato if formato.endswith("s") else formato + "s"


def persona(st, cfg):
    c = cfg["persona"]
    n, temas = st["total"], st["temas"]
    ordem = [temas[t["indice"]] for t in st["top_temas"]]
    base = st["tematicos"] or 1
    if st["tematicos_pct"] >= cfg["tematicos_min_pct"] and ordem:
        s1 = 100 * ordem[0]["posts"] / base
        s2 = s1 + (100 * ordem[1]["posts"] / base if len(ordem) > 1 else 0)
        if s1 >= c["especialista_top1_pct"]:
            return {"arquetipo": "especialista", "titulo": f"Especialista em {ordem[0]['rotulo']}",
                    "porque": f"{ordem[0]['posts']} posts, {s1:.0f}% dos que têm tema, são de {ordem[0]['rotulo']}"}
        if len(ordem) > 1 and s2 >= c["dupla_top2_pct"]:
            return {"arquetipo": "dupla", "titulo": f"{ordem[0]['rotulo']} + {ordem[1]['rotulo']}",
                    "porque": f"os dois maiores temas somam {s2:.0f}% dos posts com tema"}
        if st["n_efetivo_temas"] >= c["ecletico_n_efetivo"] and s1 <= c["ecletico_top1_max_pct"]:
            return {"arquetipo": "ecletico", "titulo": "Curioso de tudo um pouco",
                    "porque": f"seus salvos se espalham por cerca de {st['n_efetivo_temas']:.0f} temas, e o maior tem só {s1:.0f}%"}
    tri = st["melhor_trimestre"]
    if tri and 100 * tri["posts"] / n >= c["ondas_trimestre_pct"]:
        return {"arquetipo": "ondas", "titulo": "Salvos em modo maratona",
                "porque": f"3 meses seguidos, a partir de {nome_mes(tri['inicio'])}, concentram {100 * tri['posts'] / n:.0f}% da coleção"}
    fmt, qtd = next(iter(st["formato"].items()))
    if 100 * qtd / n >= c["feed_formato_pct"]:
        if st["com_hora"] and st["noite_pct"] >= c["feed_noite_pct"]:
            return {"arquetipo": "feed_noturno", "titulo": "Rolando o feed de madrugada",
                    "porque": f"{100 * qtd / n:.0f}% dos salvos são {plural(fmt)} e {st['noite_pct']:.0f}% foram postados entre 22h e 5h"}
        return {"arquetipo": "fiel_ao_formato", "titulo": f"Fiel aos {plural(fmt)}",
                "porque": f"{100 * qtd / n:.0f}% da coleção é {fmt}"}
    if st["tematicos_pct"] >= cfg["tematicos_min_pct"] and len(ordem) > 1:
        return {"arquetipo": "equilibrado", "titulo": f"Equilibrado entre {ordem[0]['rotulo']} e {ordem[1]['rotulo']}",
                "porque": f"nenhum tema passa de {100 * ordem[0]['posts'] / base:.0f}% e o segundo vem logo atrás"}
    if st["tematicos_pct"] >= cfg["tematicos_min_pct"] and ordem:
        return {"arquetipo": "foco_unico", "titulo": f"Em foco: {ordem[0]['rotulo']}",
                "porque": f"é o único tema que se destaca ({ordem[0]['posts']} posts)"}
    return {"arquetipo": "sem_rotulo", "titulo": "Um feed sem rótulo",
            "porque": f"só {st['tematicos_pct']:.0f}% dos posts têm tema que possamos mostrar; a coleção fala por formato e ritmo"}


def montar(st, posts, cfg, termo=None, cobertura=None):
    n = st["total"]
    slides, pulados = [], []
    ano = st["ano"]

    def add(**k):
        k.setdefault("apoio", ""); k.setdefault("dados", []); k.setdefault("extra", {}); slides.append(k)

    def pula(i, motivo):
        pulados.append({"slide": i, "motivo": motivo})

    apoio = []
    if n < cfg["aviso_amostra_pequena"]:
        apoio.append(f"Coleção pequena ({n} posts): leia os percentuais com cuidado.")
    if cobertura:
        apoio.append(f"Cobertura: {cobertura}.")
    add(id="capa", kicker=f"Seus salvos de {ano}", titulo=f"{f(n)} posts salvos", destaque=f(n),
        texto="Sua coleção, contada por código a partir do resumo que você trouxe.", apoio=" ".join(apoio),
        extra={"marquee": [k for k, _ in st["hashtags_top"][:14]]})

    fmt, qtd = next(iter(st["formato"].items()))
    p = 100 * qtd / n
    add(id="formato", kicker="Formato", destaque=f"{p:.0f}%",
        titulo=f"{p:.0f}% são {plural(fmt)}" if p >= 50 else "Uma mistura de formatos",
        texto=f"{f(qtd)} dos seus {f(n)} salvos são {plural(fmt)}.",
        dados=[[k, v, f"{100 * v / n:.0f}%"] for k, v in st["formato"].items()])

    meses = st["mes"]
    if len(meses) >= cfg["mes_min_meses"]:
        pico = max(meses, key=lambda k: (meses[k], k))
        tri = st["melhor_trimestre"]
        add(id="mes", kicker="Mês de pico", destaque=f(meses[pico]), titulo=f"{nome_mes(pico).capitalize()} foi o seu pico",
            texto=f"{meses[pico]} posts criados nesse mês.",
            apoio=((f"Os 3 meses mais fortes seguidos somam {f(tri['posts'])} posts ({100 * tri['posts'] / n:.0f}%). " if tri else "")
                   + (f"{st['criados_fora_do_ano']} posts foram criados antes de {ano} e salvos neste ano." if st["criados_fora_do_ano"] else "")).strip(),
            dados=[[nome_mes(k), v] for k, v in meses.items()])
    else:
        pula("mes", f"posts em apenas {len(meses)} mês(es)")

    if st["com_hora"] and 100 * st["com_hora"] / n >= cfg["ritmo_min_com_hora_pct"]:
        dia = max(st["dia_da_semana"], key=lambda k: (st["dia_da_semana"][k], -k))
        faixas = {nm: sum(v for h, v in st["hora"].items() if a <= h <= b) for nm, a, b in FAIXAS}
        faixa = max(faixas, key=lambda k: faixas[k])
        add(id="ritmo", kicker="Ritmo", destaque=faixa, titulo=f"Seus posts salvos chegam mais de {faixa}",
            texto=f"E o dia mais forte é {DIAS[dia]}.",
            apoio="Hora e dia são da criação do post, não do momento em que você salvou.",
            dados=[[k, v] for k, v in faixas.items()],
            extra={"hora": [st["hora"].get(h, 0) for h in range(24)], "dia": [st["dia_da_semana"].get(d, 0) for d in range(7)], "dia_nomes": DIAS})
    else:
        pula("ritmo", "hora indisponível em boa parte dos posts")

    if len(st["temas"]) >= 2 and st["tematicos_pct"] >= cfg["tematicos_min_pct"]:
        add(id="mapa_temas", kicker="Mapa de temas", destaque=f"{len(st['temas'])}",
            titulo="Os assuntos que mais aparecem nos seus salvos",
            texto="Os temas nasceram das hashtags dos seus próprios posts, e não de uma lista pronta.",
            apoio=f"{st['tematicos_pct']:.0f}% dos posts entraram em algum tema." + (" Vale revisar os rótulos: os temas ainda deixam muito de fora." if st["revisar_temas"] else ""),
            dados=[[t["rotulo"], t["posts"], f"{t['pct']:.0f}%"] for t in st["temas"]])
    elif st["sem_sinal_pct"] >= 50:
        add(id="sem_texto", kicker="Seus salvos falam por imagem", destaque=f"{st['sem_sinal_pct']:.0f}%",
            titulo="A maioria dos seus salvos não tem tema para mostrar",
            texto=f"{f(st['sem_sinal'])} posts não trazem hashtag utilizável, então não inventamos tema.",
            apoio="Aqui os protagonistas são formato, mês e ritmo.")
        pula("mapa_temas", "pouco texto classificável")
    else:
        pula("mapa_temas", "poucos posts caíram em temas")

    piso = max(cfg["tema_slide_min_abs"], round(n * cfg["tema_slide_min_pct"] / 100))
    ordem = [st["temas"][t["indice"]] for t in st["top_temas"]]
    dest = [t for t in ordem if t["posts"] >= piso][: cfg["max_slides_tema"]]
    for t in dest:
        add(id=f"tema:{t['semente']}", kicker="Tema", destaque=f"{t['pct']:.0f}%", titulo=t["rotulo"],
            texto=f"{f(t['posts'])} dos seus salvos são sobre {t['rotulo']}.",
            apoio="Hashtags que formam este tema: " + ", ".join("#" + s for s in t["sinais"]) + ".",
            extra={"sinais": t["sinais"], "posts": t["posts"]})
    pode_ecletico = st["tematicos_pct"] >= cfg["tematicos_min_pct"] and st["n_efetivo_temas"] >= cfg["persona"]["ecletico_n_efetivo"] / 2
    if st["temas"] and not dest and pode_ecletico:
        add(id="tudo_um_pouco", kicker="Tema", destaque=f"{st['n_efetivo_temas']:.0f}", titulo="Você é de tudo um pouco",
            texto="Nenhum assunto sozinho domina a sua coleção.", apoio=f"O maior tema tem {ordem[0]['pct']:.0f}% dos posts.")
    elif not dest:
        pula("temas", "nenhum tema se destaca, ou poucos posts têm tema")

    if st["criadores_distintos"]:
        d, t1 = st["criadores_distintos"], st["criador_1_posts"]
        add(id="criadores", kicker="Quem você salva", destaque=f(d), titulo=f"{f(d)} criadores diferentes",
            texto=f"O criador mais salvo aparece em {t1} posts ({100 * t1 / n:.0f}% da coleção).",
            apoio="Nenhum @ é mostrado: são contas de outras pessoas.")
    else:
        pula("criadores", "sem identificador de criador no resumo")

    if st["posts_com_hashtag"] >= cfg["hashtags_min_posts"]:
        add(id="hashtags", kicker="Hashtags", destaque=f(st["posts_com_hashtag"]), titulo="As hashtags que mais se repetem",
            texto=f"{f(st['posts_com_hashtag'])} posts trazem hashtags úteis.",
            dados=[[f"#{k}", v] for k, v in st["hashtags_top"][:10]])
    else:
        pula("hashtags", "poucos posts com hashtag")

    if st["curtidas_disponiveis"] and 100 * st["curtidas_disponiveis"] / n >= cfg["alcance_min_pct"]:
        add(id="alcance", kicker="Alcance", destaque=f(st["curtidas_top"][0]), titulo="O post mais curtido que você salvou",
            texto=f"A mediana dos seus salvos é {f(st['curtidas_mediana'])} curtidas.",
            apoio="Curtidas são do post, não suas: medem o quanto o que você salva viraliza.")
    else:
        pula("alcance", "curtidas ausentes na maioria dos posts")

    fs = st["fases"]
    mm = cfg["fases_min_posts_por_metade"]
    ok_fases = False
    if fs and all(x["lider"] is not None and x["posts_tematicos"] >= mm for x in fs) and fs[0]["lider"] != fs[1]["lider"]:
        a, b = fs[0]["lider"], fs[1]["lider"]
        sa = [100 * x["por_tema"].get(a, 0) / x["posts_tematicos"] for x in fs]
        sb = [100 * x["por_tema"].get(b, 0) / x["posts_tematicos"] for x in fs]
        d = cfg["fases_min_delta_pct"]
        ok_fases = sa[0] - sa[1] >= d and sb[1] - sb[0] >= d
    if ok_fases:
        ta, tb = st["temas"][a], st["temas"][b]
        add(id="fases", kicker="Seu ano em duas fases", destaque="2", titulo=f"De {ta['rotulo']} para {tb['rotulo']}",
            texto=f"Na primeira metade do período, {ta['rotulo']} liderou ({sa[0]:.0f}% dos posts com tema). Na segunda, foi {tb['rotulo']} ({sb[1]:.0f}%).")
    else:
        pula("fases", "não houve mudança clara de liderança entre as metades")

    if termo:
        k = S.chave(termo)
        c = sum(1 for conj, p_ in zip(st["_conjuntos"], posts) if k in {S.chave(s) for s in p_.sinais})
        if c >= 3 and not S.sensivel(k):
            add(id="termo", kicker="O termo que você escolheu", destaque=f(c), titulo=f"{c} salvos falam de {termo}",
                texto="Contado nas hashtags e termos do seu resumo.")
        else:
            pula("termo", "menos de 3 ocorrências (ou termo reservado)")

    pr = persona(st, cfg)
    add(id="persona", kicker="Sua persona", destaque="", titulo=pr["titulo"], texto=f"Porque {pr['porque']}.",
        apoio="Calculada por regra sobre os seus números. Pode ser renomeada.", extra={"arquetipo": pr["arquetipo"]})

    add(id="fechamento", kicker="Resumo", destaque=f(n), titulo=f"Seu {ano} em salvos",
        texto="Todos os números vêm de contagem. Nenhum veio de um modelo de linguagem.",
        apoio=("O agrupamento por mês usa a data de criação do post, não a de salvamento. "
               f"{st['sem_sinal_pct']:.0f}% sem hashtag utilizável, {st['misto_pct'] + st['sem_tema_pct']:.0f}% sem tema claro."),
        dados=[["Posts", n], ["Formato dominante", fmt], ["Temas", len(st["temas"])], ["Criadores distintos", st["criadores_distintos"]]])
    return slides, pulados, pr
