"""Transforma uma conversa do WhatsApp nos dados dos 7 stories.

Saída: um dicionário "retro" que o template desenha. Só números agregados e
palavras que passaram pelos guardrails. Nenhuma mensagem é copiada.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import median

from .. import guardrails as gr
from .comum import Vocabulario, s
from .texto import (DIAS, DIAS_LONGO, MESES, canon_token, fmt, fmt_duracao, fmt_hora,
                    intervalo_semana, nomes_proprios, normaliza, tokens)

MOODS = ("familia", "galera", "trabalho", "dupla", "comunidade")

PISTAS = {
    "trabalho": {"reuniao", "cliente", "clientes", "entrega", "prazo", "deploy", "projeto", "call", "planilha",
                 "relatorio", "apresentacao", "demanda", "sprint", "alinhamento", "alinhar", "task", "jira",
                 "equipe", "gestor", "meta", "metas", "daily", "pauta", "contrato", "proposta", "briefing"},
    "familia": {"mae", "mainha", "pai", "painho", "vo", "vovo", "tia", "tio", "filho", "filha", "neto", "neta",
                "prima", "primo", "familia", "almoco", "sobrinho", "sobrinha", "benca", "mamae", "papai", "netinho"},
    "comunidade": {"condominio", "sindico", "sindica", "portaria", "porteiro", "vizinho", "vizinhos", "apartamento",
                   "apto", "elevador", "encomenda", "moradores", "morador", "garagem", "assembleia", "salao", "zelador"},
}

RE_BOMDIA = re.compile(r"\bbo[mn]+ dia+\b", re.I)
RE_CONVITE = re.compile(r"\b(bora+|vamos|partiu|quando vai|que dia|que horas|vai rolar|quem vai|quem topa)\b", re.I)
RE_AJUDA = re.compile(r"\b(algu[eé]m (sabe|viu|tem|indica|conhece|pode|empresta)|preciso de ajuda|me ajuda)", re.I)
RE_OBRIGADO = re.compile(r"\b(obrigad[oa]s?|valeu|gratid[aã]o|agrade[cç]o)\b", re.I)
RE_AVISO = re.compile(r"\b(aviso|aten[cç][aã]o|comunicado|lembrete|informamos|importante)\b", re.I)
RE_FESTA = re.compile(r"\b(parab[eé]ns|feliz anivers|niver|festa|churras|comemora|arrai[aá]|natal|ano novo)", re.I)
RE_BEMVINDO = re.compile(r"\bbem[- ]vind[oa]s?\b", re.I)

# palavras que aparecem em nomes de contato mas não identificam ninguém
NAO_NOMES = {"tia", "tio", "mae", "pai", "vovo", "avo", "prima", "primo", "irma", "irmao", "dona", "seu", "sra",
             "dra", "pessoa", "morador", "moradora", "amor", "vida", "familia", "time", "grupo", "filho", "filha",
             "sogra", "sogro", "cunhado", "cunhada", "chefe", "vizinho", "vizinha"}

ROTULO_VITRINE = {"familia": "A família", "galera": "O grupo", "trabalho": "O time", "dupla": "Vocês dois",
                  "comunidade": "A comunidade"}


def detectar_mood(msgs, pessoas: int) -> str:
    if pessoas <= 2:
        return "dupla"
    cont = Counter()
    n = 0
    for m in msgs[:20000]:
        for t in tokens(m.texto):
            c = canon_token(t)
            n += 1
            for mood, pistas in PISTAS.items():
                if c in pistas:
                    cont[mood] += 1
    por_mil = {k: v * 1000 / max(n, 1) for k, v in cont.items()}
    if pessoas >= 40 or (por_mil.get("comunidade", 0) > 4 and pessoas >= 8):
        return "comunidade"
    melhor = max(por_mil.items(), key=lambda x: x[1], default=(None, 0))
    if melhor[0] and melhor[1] > 3:
        return melhor[0]
    return "galera"


def _ano_padrao(msgs) -> int:
    anos = Counter(m.quando.year for m in msgs)
    ultimo = max(anos)
    if anos[ultimo] < 50 and (ultimo - 1) in anos:
        return ultimo - 1
    return ultimo


def primeiro_nome(nome: str) -> str:
    p = re.sub(r"[^\wÀ-ÿ\s]", "", nome).strip().split()
    return p[0].title() if p else nome


def analisar(msgs, *, mood=None, modo="vitrine", ano=None, nome_grupo=None, politica=None) -> dict:
    politica = politica or gr.Politica()
    rel = gr.Relatorio()
    if not msgs:
        raise ValueError("Nenhuma mensagem encontrada. Confira se o arquivo é a exportação do WhatsApp.")

    ano = ano or _ano_padrao(msgs)
    doano = [m for m in msgs if m.quando.year == ano and m.tipo not in ("apagada", "ligacao")]
    if len(doano) < 30:
        raise ValueError(f"Só {len(doano)} mensagens em {ano}. É pouco para uma retrospectiva (mínimo: 30).")
    doano.sort(key=lambda m: m.quando)

    autores = Counter(m.autor for m in doano)
    pessoas = len(autores)
    mood = mood or detectar_mood(doano, pessoas)
    if mood not in MOODS:
        raise ValueError(f"Mood inválido: {mood}. Use um de: {', '.join(MOODS)}")
    if mood == "comunidade":
        modo = "vitrine"  # obrigatório: sem nomes e sem métricas individuais
    mostra_nomes = modo == "grupo" and mood in ("familia", "galera", "dupla")
    titulo = (nome_grupo or ROTULO_VITRINE[mood]) if modo == "grupo" else ROTULO_VITRINE[mood]

    # ------------------------------------------------ nomes protegidos
    nomes_canon = set()
    for a in autores:
        for p in re.split(r"[\s.\-_]+", a):
            c = canon_token(p)
            if len(c) >= 3 and c not in NAO_NOMES:
                nomes_canon.add(c)
    termos_grupo = {canon_token(p) for p in (nome_grupo or "").split() if len(canon_token(p)) >= 4} - NAO_NOMES

    # ------------------------------------------------ guardrails por mensagem
    textos_ok, flags = [], []
    for m in doano:
        cats = set()
        if m.tipo == "texto":
            limpo, n = gr.limpar_dados_pessoais(m.texto)
            rel.dados_pessoais_removidos += n
            cats = gr.categorias(limpo)
            rel.conta(cats)
            fora = bool(cats & politica.fora_dos_tops)
            if fora:
                rel.mensagens_fora_dos_tops += 1
                rel.termos_unicos_bloqueados |= gr.termos_bloqueados(limpo, politica.fora_dos_tops)
            else:
                textos_ok.append((m, limpo))
        flags.append(cats)
    rel.mensagens_analisadas = len(doano)
    gr.checar_tema_dominante(rel.por_categoria, sum(1 for m in doano if m.tipo == "texto"))

    protegidos = nomes_canon | termos_grupo | nomes_proprios(t for _, t in textos_ok)
    k_anon = 2 if pessoas <= 2 else 3
    voc = Vocabulario(protegidos, politica, rel, k=k_anon)
    for m, t in textos_ok:
        voc.adiciona(t, m.autor)

    # ------------------------------------------------ tempo
    total = len(doano)
    por_hora = [0] * 24
    por_10 = [0] * 144
    por_dia = [0] * 7
    matriz = [[0] * 24 for _ in range(7)]
    por_semana = [0] * 52
    por_dia_ano = defaultdict(int)
    tipos = Counter(m.tipo for m in doano)
    for m in doano:
        q = m.quando
        por_hora[q.hour] += 1
        por_10[q.hour * 6 + q.minute // 10] += 1
        por_dia[q.weekday()] += 1
        matriz[q.weekday()][q.hour] += 1
        por_semana[min(51, (q.timetuple().tm_yday - 1) // 7)] += 1
        por_dia_ano[q.date()] += 1
    dias_ativos = len(por_dia_ano)

    jan = [sum(por_10[(i + d) % 144] for d in (-1, 0, 1)) for i in range(144)]
    pico10 = max(range(144), key=lambda i: jan[i])
    hora_pico = fmt_hora(pico10 * 10)
    dia_pico = max(range(7), key=lambda d: por_dia[d])
    hora_pico_dia = max(range(24), key=lambda h: matriz[dia_pico][h])

    gaps = []
    for a, b in zip(doano, doano[1:]):
        if a.autor != b.autor:
            d = (b.quando - a.quando).total_seconds()
            if 0 <= d <= 3 * 3600:
                gaps.append(d)
    resp = median(gaps) if gaps else 0

    # quem abre e quem fecha o dia (dia vai das 5h às 5h)
    abre, fecha = Counter(), Counter()
    hora_abre, hora_fecha = [], []
    por_dia_log = defaultdict(list)
    for m in doano:
        por_dia_log[(m.quando - timedelta(hours=5)).date()].append(m)
    for lst in por_dia_log.values():
        abre[lst[0].autor] += 1
        fecha[lst[-1].autor] += 1
        q0, q1 = lst[0].quando, lst[-1].quando
        hora_abre.append(q0.hour * 60 + q0.minute)
        m1 = q1.hour * 60 + q1.minute
        hora_fecha.append(m1 + 1440 if q1.hour < 5 else m1)
    h_abre = fmt_hora(median(hora_abre)) if hora_abre else "—"
    h_fecha = fmt_hora(median(hora_fecha) % 1440) if hora_fecha else "—"

    # ------------------------------------------------ sinais para a personalidade
    txts = [t for _, t in textos_ok]
    n_txt = max(1, len(txts))
    dias_bomdia = len({m.quando.date() for m, t in textos_ok if RE_BOMDIA.search(t)})
    f = {
        "madrugada": sum(por_hora[0:5]) / total,
        "manha": sum(por_hora[5:9]) / total,
        "fds": (por_dia[5] + por_dia[6]) / total,
        "risada": voc.risadas / total,
        "midia": (tipos["midia"] + tipos["figurinha"]) / total,
        "audio": tipos["audio"] / total,
        "doc": tipos["documento"] / total,
        "ritual": dias_bomdia / max(1, dias_ativos),
        "convite": sum(1 for t in txts if RE_CONVITE.search(t)) / n_txt,
        "ajuda": sum(1 for t in txts if RE_AJUDA.search(t) or RE_OBRIGADO.search(t)) / n_txt,
        "aviso": sum(1 for t in txts if RE_AVISO.search(t)) / n_txt,
        "festa": sum(1 for t in txts if RE_FESTA.search(t)) / n_txt,
        "len_med": sum(len(t) for t in txts) / n_txt,
        "ativos": dias_ativos / 365,
    }
    # quantas pessoas puxam conversa (depois de 2 h de silêncio)
    iniciadores = Counter()
    for a, b in zip(doano, doano[1:]):
        if (b.quando - a.quando).total_seconds() > 7200:
            iniciadores[b.autor] += 1
    f["iniciadores"] = len([k for k, v in iniciadores.items() if v >= 3]) / max(1, pessoas)
    turnos, atual = [], 1
    for a, b in zip(doano, doano[1:]):
        if a.autor == b.autor:
            atual += 1
        else:
            turnos.append(atual)
            atual = 1
    f["turno"] = sum(turnos) / max(1, len(turnos))
    if pessoas == 2:
        (a1, n1), (a2, n2) = autores.most_common(2)
        f["equilibrio"] = n2 / n1
    else:
        f["equilibrio"] = 0

    # ------------------------------------------------ momento (pico com guardrail)
    notas_gr = []
    momento = None
    if mood == "dupla":
        candidatos = sorted(por_dia_ano.items(), key=lambda x: -x[1])[:5]
        for dia, n in candidatos:
            idx = [i for i, m in enumerate(doano) if m.quando.date() == dia]
            if _pico_limpo(idx, flags, politica):
                momento = {"tipo": "dia", "data": dia, "n": n}
                break
            notas_gr.append("pico")
    else:
        ordem = sorted(range(52), key=lambda i: -por_semana[i])[:3]
        for w in ordem:
            if por_semana[w] == 0:
                break
            idx = [i for i, m in enumerate(doano) if min(51, (m.quando.timetuple().tm_yday - 1) // 7) == w]
            if _pico_limpo(idx, flags, politica):
                momento = {"tipo": "semana", "idx": w, "n": por_semana[w], "msgs": idx}
                break
            notas_gr.append("pico")
    pulou_pico = len(notas_gr)

    # ------------------------------------------------ montagem
    pouco = total < 300 or dias_ativos < 30
    nota_filtro = (f"filtro ativo: {fmt(rel.mensagens_fora_dos_tops)} mensagens sensíveis ficaram fora dos tops"
                   if rel.mensagens_fora_dos_tops else "filtro ativo: nenhuma mensagem sensível encontrada")
    slots = []

    # 1. abertura
    perfil = _perfil(mood, f, voc, dict(total=total, dias=dias_ativos, midias=tipos["midia"] + tipos["figurinha"],
                                         audios=tipos["audio"], resp=resp, dia_pico=dia_pico, hora_pico=hora_pico,
                                         dias_bomdia=dias_bomdia, pessoas=pessoas))
    slots.append({"id": "abertura", "ok": True, "pessoas": pessoas, "periodo": f"1º de janeiro a 31 de dezembro de {ano}",
                  "marquee": perfil["marquee"] if mood == "galera" else f"{ano} ✷", "manchete": _abertura(mood, perfil, pessoas, voc, ano)})

    # 2. número
    min_por_msg = 525600 / total
    cada = fmt_duracao(min_por_msg * 60) if min_por_msg >= 1 else f"{max(1, round(min_por_msg * 60))} segundos"
    extras = []
    if mood == "comunidade":
        cont = [("🙋", "pedidos de ajuda", sum(1 for t in txts if RE_AJUDA.search(t))),
                ("🙏", "agradecimentos", sum(1 for t in txts if RE_OBRIGADO.search(t))),
                ("📣", "avisos", sum(1 for t in txts if RE_AVISO.search(t))),
                ("👋", "boas-vindas", sum(1 for t in txts if RE_BEMVINDO.search(t)))]
        extras = [list(x) for x in cont if x[2] > 0]
    slots.append({"id": "numero", "ok": True, "total": total, "dias": dias_ativos, "audios": tipos["audio"],
                  "midias": tipos["midia"] + tipos["figurinha"], "documentos": tipos["documento"],
                  "cada": cada, "extras": extras,
                  "sticker": "Alguém aqui dorme?" if f["madrugada"] > .08 else "Alguém aqui trabalha?"})

    # 3. ritmo
    if pouco:
        slots.append({"id": "ritmo", "ok": False, "motivo": "menos de 300 mensagens ou 30 dias ativos"})
    else:
        nota = ""
        if mostra_nomes and mood != "dupla":
            a1 = primeiro_nome(abre.most_common(1)[0][0])
            f1 = primeiro_nome(fecha.most_common(1)[0][0])
            nota = f"{a1} abre o dia. {f1} dá o último boa-noite." if a1 != f1 else f"{a1} abre e fecha o dia."
        abre_nome = fecha_nome = None
        if mood == "dupla" and mostra_nomes:
            abre_nome = primeiro_nome(abre.most_common(1)[0][0])
            fecha_nome = primeiro_nome(fecha.most_common(1)[0][0])
        slots.append({"id": "ritmo", "ok": True, "horas": normaliza(por_hora), "dias": normaliza(por_dia),
                      "matriz": [normaliza(r) for r in matriz] if max(map(max, matriz)) else matriz,
                      "matriz_max": max(map(max, matriz)),
                      "hora_pico": hora_pico, "hora_pico_idx": pico10 // 6, "dia_pico": dia_pico,
                      "dia_pico_nome": DIAS[dia_pico], "hora_pico_dia": hora_pico_dia,
                      "abre": h_abre, "fecha": h_fecha, "resposta": fmt_duracao(resp) if resp else "—",
                      "manchete": _ritmo(mood, dia_pico, hora_pico, hora_pico_dia, h_abre, h_fecha, abre_nome, fecha_nome),
                      "nota": nota})

    # 4. voz
    palavras = voc.top_palavras(6)
    frases = voc.top_frases(5)
    emj = voc.top_emojis(5)
    if len(palavras) + len(emj) < 3:
        slots.append({"id": "voz", "ok": False, "motivo": "pouco texto depois dos filtros"})
    else:
        dias_por_palavra = _dias_por_palavra(textos_ok, [p for p, _ in palavras[:3]])
        slots.append({"id": "voz", "ok": True, "palavras": palavras, "frases": frases, "emojis": emj,
                      "risadas": voc.risadas, "risada": voc.risada(), "dias_palavra": dias_por_palavra,
                      "manchete": _voz(mood, palavras, frases, emj, voc), "nota": nota_filtro})

    # 5. momento
    if pouco or not momento:
        slots.append({"id": "momento", "ok": False,
                      "motivo": "sem pico claro" if not pouco else "menos de 300 mensagens ou 30 dias ativos"})
    elif momento["tipo"] == "dia":
        d = momento["data"]
        cal = [por_dia_ano.get(date(ano, 1, 1) + timedelta(days=i), 0) for i in range(365)]
        slots.append({"id": "momento", "ok": True, "tipo": "dia", "calendario": normaliza(cal),
                      "pico_idx": (d - date(ano, 1, 1)).days, "data": f"{d.day}/{d.month}", "n": momento["n"],
                      "manchete": "O dia em que vocês mais conversaram.",
                      "detalhe": f"{fmt(momento['n'])} mensagens num dia só.",
                      "nota": "pico conferido pelos guardrails" + (" · um pico anterior foi pulado por cuidado" if pulou_pico else "")})
    else:
        w = momento["idx"]
        media = total / 52
        voc_pico = Vocabulario(protegidos, politica, gr.Relatorio(), k=k_anon)
        for i in momento["msgs"]:
            if not (flags[i] & politica.fora_dos_tops) and doano[i].tipo == "texto":
                voc_pico.adiciona(gr.limpar_dados_pessoais(doano[i].texto)[0], doano[i].autor)
        temas = []
        for c, k in voc_pico.palavras.most_common(80):
            base = voc.palavras.get(c, k) / 52
            if k >= 3 and k / (base + 1) >= 1.5 and voc_pico.compartilhado(c):
                temas.append(voc_pico.grafia(c))
            if len(temas) == 3:
                break
        interv = intervalo_semana(ano, w)
        slots.append({"id": "momento", "ok": True, "tipo": "semana", "semanas": normaliza(por_semana), "pico_idx": w,
                      "manchete": _momento(mood, interv), "temas": temas,
                      "detalhe": f"{interv} · {fmt(momento['n'])} mensagens · {str(round(momento['n'] / media, 1)).replace('.', ',')}× a média",
                      "nota": "pico conferido pelos guardrails" + (" · um pico anterior foi pulado por cuidado" if pulou_pico else "")})

    # 6. personalidade
    slots.append({"id": "personalidade", "ok": True, **{k: perfil[k] for k in ("nome", "tagline", "traits", "porque")}})

    # 7. resumo
    voz_tile = (emj[0][0] + (" " + emj[1][0] if len(emj) > 1 else "")) if emj else (palavras[0][0] if palavras else "—")
    if mood in ("galera",) and voc.risada() and voc.risadas > total * .05:
        voz_tile, voz_rot = voc.risada(), "Bordão"
    elif mood in ("trabalho", "comunidade", "dupla") and palavras:
        voz_tile, voz_rot = palavras[0][0], "Palavra"
    else:
        voz_rot = "Voz"
    ritmo_tile = f"{DIAS[dia_pico]} · {hora_pico_dia}h" if not pouco else f"{dias_ativos} dias"
    slots.append({"id": "resumo", "ok": True, "tiles": [["Mensagens", fmt(total)], ["Pico" if mood == "galera" else "Ritmo", ritmo_tile],
                                                         [voz_rot, voz_tile], ["Perfil", perfil["nome"].split(" ", 1)[-1]]],
                  "hashtag": "#NossoAnoEmStories"})

    rel.itens_individuais_protegidos = voc.individuais()
    retro = {
        "versao": 1, "fonte": "whatsapp", "mood": mood, "modo": modo, "ano": ano, "titulo": titulo,
        "pessoas": pessoas, "slots": slots,
        "guardrails": rel.como_dict(politica),
    }
    gr.auditar(retro, politica, nomes_proibidos=([] if mostra_nomes else list(nomes_canon)))
    return retro


def _pico_limpo(idx, flags, politica) -> bool:
    if not idx:
        return False
    cuidado = sum(1 for i in idx if flags[i] & {"saude_luto"})
    sensivel = sum(1 for i in idx if flags[i] & politica.fora_dos_tops)
    return cuidado / len(idx) <= 0.02 and sensivel / len(idx) <= 0.15


def _dias_por_palavra(textos_ok, palavras):
    res = {}
    for p in palavras:
        c = canon_token(p)
        res[p] = len({m.quando.date() for m, t in textos_ok if c in {canon_token(x) for x in tokens(t)}})
    return res


# ---------------------------------------------------------------- textos
def _abertura(mood, perfil, pessoas, voc, ano):
    if mood == "familia":
        fr = voc.top_frases(1)
        alvo = fr[0][0] if fr else "bom dia"
        return f"Um ano inteiro de *{alvo}*, foto de almoço e conversa boa."
    if mood == "galera":
        return perfil["manchete_abertura"]
    if mood == "trabalho":
        return "do time, em 7 stories."
    if mood == "dupla":
        return f"*{ano}* de vocês dois."
    return f"{fmt(pessoas)} pessoas. Um ano de comunidade."


def _ritmo(mood, dia, hora_pico, hora_pico_dia, abre, fecha, abre_nome, fecha_nome):
    dl = DIAS_LONGO[dia]
    art = "o" if dia >= 5 else "a"
    if mood == "familia":
        return f"A família acorda às {abre}. E {art} {dl} é *sagrad{art}*."
    if mood == "galera":
        return f"O pico de vocês é *{dl}, {hora_pico}.*"
    if mood == "trabalho":
        return f"{dl.capitalize()}, {hora_pico_dia}h: a hora em que o time mais conversa."
    if mood == "dupla":
        if abre_nome and fecha_nome and abre_nome != fecha_nome:
            return f"{abre_nome} puxa assunto de manhã. {fecha_nome} fecha a conversa à noite."
        return f"Um puxa assunto às {abre}. O outro fecha a conversa às {fecha}."
    return f"{hora_pico.split('h')[0]}h: a hora em que a comunidade conversa."


def _voz(mood, palavras, frases, emj, voc):
    if mood == "familia":
        if len(emj) >= 2:
            atras = f" “{frases[0][0]}” veio logo atrás." if frases else ""
            return f"{emj[0][0]} e {emj[1][0]} dividiram o pódio.{atras}"
        return f"“{(frases or palavras)[0][0]}” foi a frase do ano."
    if mood == "galera":
        if voc.risada() and voc.risadas >= 20:
            return f"“{voc.risada()}” apareceu *{fmt(voc.risadas)}* vezes."
        return f"“{palavras[0][0]}” foi a palavra do ano."
    if mood == "trabalho":
        if len(palavras) >= 2:
            e = f" {emj[0][0]} foi o emoji." if emj else ""
            return f"“{palavras[0][0]}” e “{palavras[1][0]}” foram as palavras do ano.{e}"
        return f"“{palavras[0][0]}” foi a palavra do ano."
    if mood == "dupla":
        return "As palavras que só vocês dois usam."
    alvo = frases[0][0] if frases else palavras[0][0]
    return f"“{alvo}”"


def _momento(mood, interv):
    return {
        "familia": f"A semana de {interv}.",
        "galera": "A semana em que ninguém parou de falar.",
        "trabalho": "A semana mais intensa do time.",
        "comunidade": "A semana em que a comunidade mais conversou.",
    }.get(mood, f"A semana de {interv}.")


PERFIS = {
    "familia": [
        ("a família-relógio", "Rituais que nunca falham.", "Ritual"),
        ("a família-central de notícias", "Aconteceu? Já tem foto no grupo.", "Presença"),
        ("a família-festa", "Qualquer data vira comemoração.", "Festa"),
    ],
    "galera": [
        ("o grupo-madrugada", "Quando o mundo dorme, vocês começam.", "Madrugada"),
        ("o grupo-meme", "Uma figurinha vale mais que mil palavras.", "Meme"),
        ("o grupo do bora", "Sempre tem um plano. Às vezes ele sai.", "Convite"),
    ],
    "trabalho": [
        ("o time-ponte", "Conectam tudo e todos.", "Conexão"),
        ("o time-foguete", "Pergunta feita, resposta dada.", "Velocidade"),
        ("o time-biblioteca", "Tudo documentado, nada se perde.", "Registro"),
    ],
    "dupla": [
        ("a dupla pingue-pongue", "Ninguém deixa a bola cair.", "Troca"),
        ("a dupla-eco", "Um fala, o outro completa.", "Eco"),
        ("a dupla-carta", "Mensagem curta não é com vocês.", "Carta"),
    ],
    "comunidade": [
        ("a comunidade-mutirão", "Quando alguém pede, alguém aparece.", "Ajuda"),
        ("a comunidade-mural", "Tudo o que importa passa por aqui.", "Aviso"),
        ("a comunidade-arraial", "Sempre tem um motivo para juntar.", "Festa"),
    ],
}

MARQUEE = {"o grupo-madrugada": "Nunca dorme ✷", "o grupo-meme": "Só figurinha ✷", "o grupo do bora": "Bora? ✷"}
ABERTURA_GALERA = {"o grupo-madrugada": "O grupo que nunca dorme.", "o grupo-meme": "O grupo que fala em figurinha.",
                   "o grupo do bora": "O grupo do “bora?”."}


def _perfil(mood, f, voc, d):
    resp = d["resp"] or 3600
    if mood == "familia":
        sc = [s(f["ritual"], .1, .7) * .7 + s(f["manha"], .05, .3) * .3,
              s(f["midia"], .05, .35) * .6 + s(f["ativos"], .4, 1) * .4,
              s(f["festa"], .003, .04) * .5 + s(f["risada"], .02, .2) * .3 + s(f["fds"], .28, .5) * .2]
        porque = [f"bom dia em {d['dias_bomdia']} dias · pico às {DIAS_LONGO[d['dia_pico']]}s · resposta típica de {fmt_duracao(resp)}",
                  f"{fmt(d['midias'])} fotos e vídeos · conversa em {d['dias']} dias do ano",
                  f"{round(f['festa'] * 100, 1)}% das mensagens falam de festa e parabéns · {fmt(voc.risadas)} risadas"]
    elif mood == "galera":
        sc = [s(f["madrugada"], .03, .25), s(f["midia"], .05, .3) * .5 + s(f["risada"], .05, .3) * .5, s(f["convite"], .01, .08)]
        porque = [f"pico às {d['hora_pico']} · {round(f['madrugada'] * 100)}% das mensagens depois da meia-noite"
                  + (f" · {fmt(d['audios'])} áudios" if d['audios'] else f" · {fmt(d['midias'])} mídias"),
                  f"{fmt(d['midias'])} fotos, vídeos e figurinhas · {fmt(voc.risadas)} risadas",
                  f"{round(f['convite'] * 100)}% das mensagens são convite · pico às {DIAS_LONGO[d['dia_pico']]}s"]
    elif mood == "trabalho":
        sc = [s(f["iniciadores"], .15, .7), s(-resp, -1800, -60), s(f["doc"], .003, .04) * .5 + s(f["len_med"], 40, 160) * .5]
        porque = [f"{round(f['iniciadores'] * 100)}% do time puxa assunto · resposta típica de {fmt_duracao(resp)}",
                  f"resposta típica de {fmt_duracao(resp)} · pico às {DIAS_LONGO[d['dia_pico']]}s",
                  f"mensagens com {round(f['len_med'])} caracteres em média · arquivos compartilhados o ano todo"]
    elif mood == "dupla":
        sc = [s(-resp, -900, -30) * .6 + s(-f["turno"], -3, -1) * .4, s(f["equilibrio"], .5, 1), s(f["len_med"], 35, 180)]
        porque = [f"resposta típica de {fmt_duracao(resp)} · turnos curtos · conversa em {d['dias']} dias",
                  f"equilíbrio de {round(f['equilibrio'] * 100)}% entre os dois lados da conversa",
                  f"mensagens com {round(f['len_med'])} caracteres em média"]
    else:
        sc = [s(f["ajuda"], .01, .08), s(f["aviso"], .004, .04) * .6 + s(f["midia"] + f["doc"], .05, .3) * .4, s(f["festa"], .004, .04)]
        porque = [f"{round(f['ajuda'] * 100)}% das mensagens pedem ou agradecem ajuda",
                  f"{round(f['aviso'] * 100, 1)}% das mensagens são avisos · {fmt(d['midias'])} fotos e arquivos",
                  f"{round(f['festa'] * 100, 1)}% das mensagens falam de festa"]
    perfis = PERFIS[mood]
    i = max(range(3), key=lambda k: sc[k])
    nome, tag, _ = perfis[i]
    traits = [[perfis[k][2], max(8, min(99, int(sc[k])))] for k in range(3)]
    traits.sort(key=lambda x: -x[1])
    return {"nome": nome, "tagline": tag, "traits": traits, "porque": porque[i],
            "marquee": MARQUEE.get(nome, "2026 ✷"), "manchete_abertura": ABERTURA_GALERA.get(nome, "O grupo do ano.")}
