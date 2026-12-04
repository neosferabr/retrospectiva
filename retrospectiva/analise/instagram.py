"""Seu ano no Instagram a partir do que você salvou e curtiu (mood "curadoria")."""

from __future__ import annotations

from collections import Counter

from .. import guardrails as gr
from .comum import s
from .texto import DIAS, DIAS_LONGO, fmt, fmt_duracao, fmt_hora, intervalo_semana, normaliza

TEMAS = {
    "comida": ("receit", "cozinh", "chef", "food", "comida", "doce", "bolo", "confeit", "gastro", "lanche", "airfryer", "cafe", "padaria", "jantar", "almoco"),
    "viagem": ("viag", "viaj", "travel", "trip", "turism", "praia", "mochil", "destino", "hotel", "passeio"),
    "treino": ("treino", "fitness", "gym", "academia", "crossfit", "yoga", "pilates", "corrida", "running", "musculac"),
    "humor": ("meme", "humor", "piada", "zoeira", "engracad", "funny", "comedia", "rir"),
    "moda": ("moda", "look", "style", "estilo", "fashion", "outfit", "beleza", "make", "maquiag", "skincare", "unha"),
    "casa": ("decor", "casa", "home", "apartament", "interior", "arquitet", "planta", "jardim", "organiza"),
    "estudo": ("estud", "dica", "aprend", "curso", "carreira", "ingles", "english", "produtiv", "livro", "leitura", "book"),
    "financas": ("financ", "invest", "econom", "grana", "renda"),
    "pets": ("pet", "cachorr", "dog", "gato", "cat", "focinho"),
    "arte": ("music", "musica", "arte", "art", "desenh", "ilustra", "foto", "photo", "cinema", "filme"),
    "tech": ("tech", "tecnolog", "dev", "code", "programa", "startup", "inovac", "ai"),
}

PERFIS = {
    "comida": ("chef de sofá", "Salva a receita. Pede delivery.", "Cozinha"),
    "viagem": ("viajante de salvados", "O mundo inteiro numa pasta.", "Viagem"),
    "treino": ("atleta do feed", "Treino salvo é treino começado.", "Treino"),
    "humor": ("curadoria de memes", "Seu feed é stand-up.", "Humor"),
    "moda": ("editoria de moda", "Look do dia, todo dia.", "Estilo"),
    "casa": ("arquitetura de salvados", "A casa dos sonhos já está toda salva.", "Casa"),
    "estudo": ("biblioteca ambulante", "Vai ler tudo isso. Um dia.", "Estudo"),
    "financas": ("planilha humana", "Cada post, um investimento.", "Finanças"),
    "pets": ("fã-clube de pets", "Um feed de focinhos.", "Pets"),
    "arte": ("galeria particular", "Seu feed é um museu.", "Arte"),
    "tech": ("radar de tendências", "Viu primeiro, salvou antes.", "Tendência"),
}


def _temas_de(texto: str) -> list:
    c = gr.canon_token(texto)
    return [t for t, pref in TEMAS.items() if any(p in c for p in pref)]


def analisar(exp, *, ano=None, politica=None, ocultar_contas=True) -> dict:
    # Os @ salvos são dados de outras pessoas: por padrão, não aparecem (privacidade por padrão).
    politica = politica or gr.Politica()
    rel = gr.Relatorio()
    anos = Counter(i.quando.year for i in exp.itens)
    ano = ano or max(anos)
    itens = [i for i in exp.itens if i.quando.year == ano]
    salvos = [i for i in itens if i.tipo == "salvo"] or [i for i in itens if i.tipo == "colecao"]
    curtidos = [i for i in itens if i.tipo == "curtido"]
    base = salvos or curtidos
    if len(base) < 10:
        raise ValueError(f"Só {len(base)} posts salvos/curtidos em {ano}. É pouco para uma retrospectiva.")
    verbo = "salvos" if salvos else "curtidos"
    rel.mensagens_analisadas = len(itens)

    # ------------------------------------------------ contas (com guardrails)
    contas = Counter(i.conta for i in base if i.conta and i.conta != "desconhecido")
    contas_ok = []
    for c, n in contas.most_common():
        cat = gr.contem_em_identificador(c)
        if cat and cat in politica.fora_dos_tops:
            rel.conta([cat])
            rel.mensagens_fora_dos_tops += n
            continue
        if n >= 3 and len(contas_ok) < 5:
            contas_ok.append([f"@{c}", n])
    if ocultar_contas:
        contas_ok = []

    colecoes = []
    for nome, n in sorted(exp.colecoes.items(), key=lambda x: -x[1]):
        cats = gr.categorias(nome) & politica.fora_dos_tops
        if cats:
            rel.conta(cats)
            continue
        colecoes.append([nome, n])

    # ------------------------------------------------ temas
    sinais = Counter()
    for nome, n in colecoes:
        for t in _temas_de(nome):
            sinais[t] += 3 + n
    for c, n in contas.most_common(60):
        if gr.contem_em_identificador(c):
            continue
        for t in _temas_de(c):
            sinais[t] += n

    # ------------------------------------------------ tempo
    por_hora, por_dia, por_semana = [0] * 24, [0] * 7, [0] * 52
    matriz = [[0] * 24 for _ in range(7)]
    for i in base:
        q = i.quando
        por_hora[q.hour] += 1
        por_dia[q.weekday()] += 1
        matriz[q.weekday()][q.hour] += 1
        por_semana[min(51, (q.timetuple().tm_yday - 1) // 7)] += 1
    n = len(base)
    hp = max(range(24), key=lambda h: por_hora[h])
    dp = max(range(7), key=lambda d: por_dia[d])
    noite = sum(por_hora[h] for h in (22, 23, 0, 1, 2, 3)) / n
    w = max(range(52), key=lambda k: por_semana[k])

    # ------------------------------------------------ perfil
    if sinais:
        tot = sum(sinais.values())
        top = sinais.most_common(3)
        nome, tag, _ = PERFIS[top[0][0]]
        traits = [[PERFIS[t][2], max(8, min(99, round(v / tot * 100) + 30))] for t, v in top]
        porque = f"{', '.join(PERFIS[t][2].lower() for t, _ in top)} dominam suas coleções e as contas que você mais salvou"
    else:
        if noite > .35:
            nome, tag = "colecionismo noturno", "O feed começa quando a casa dorme."
        else:
            nome, tag = "curadoria eclética", "Um pouco de tudo, muito de você."
        traits = [["Noite", max(8, s(noite, .1, .5))], ["Constância", max(8, s(sum(1 for x in por_semana if x) / 52, .3, 1))],
                  ["Variedade", max(8, s(len(contas) / max(1, n), .1, .8))]]
        porque = f"{round(noite * 100)}% dos seus {verbo} aconteceram depois das 22h"
    traits.sort(key=lambda x: -x[1])

    h = fmt_hora(hp * 60)
    if hp >= 22 or hp <= 4:
        m_ritmo = f"Você salva às {h}. Seu feed é *noturno*."
    elif hp <= 10:
        m_ritmo = f"Você salva às {h}. Feed com *café da manhã*."
    else:
        m_ritmo = f"Seu horário de salvar: *{DIAS_LONGO[dp]}, {h}*."

    if contas_ok:
        m_voz = f"Você voltou *{contas_ok[0][1]}* vezes para {contas_ok[0][0]}."
    elif colecoes:
        m_voz = f"Sua coleção favorita: *{colecoes[0][0]}*."
    else:
        m_voz = "Seu feed tem assinatura."

    nota_filtro = (f"filtro ativo: {fmt(rel.mensagens_fora_dos_tops)} itens sensíveis ficaram fora dos tops"
                   if rel.mensagens_fora_dos_tops else "filtro ativo: nenhuma conta sensível nos tops")
    interv = intervalo_semana(ano, w)
    destaque = contas_ok[0][0] if contas_ok else (colecoes[0][0] if colecoes else "—")
    slots = [
        {"id": "abertura", "ok": True, "pessoas": 1, "periodo": f"1º de janeiro a 31 de dezembro de {ano}",
         "marquee": "Salvo ✷", "manchete": f"Seu {ano} em *{fmt(n)}* posts {verbo}."},
        {"id": "numero", "ok": True, "total": n, "unidade": f"posts {verbo}",
         "cada": fmt_duracao(365 * 86400 / n), "chips": [[fmt(len(curtidos)), "curtidas"] if salvos else [fmt(len(salvos)), "salvos"],
                                                         [fmt(len(contas)), "contas diferentes"], [fmt(len(exp.colecoes)), "coleções"]]},
        {"id": "ritmo", "ok": True, "horas": normaliza(por_hora), "dias": normaliza(por_dia),
         "matriz": [normaliza(r) for r in matriz], "hora_pico": h, "hora_pico_idx": hp, "dia_pico": dp,
         "dia_pico_nome": DIAS[dp], "manchete": m_ritmo, "nota": ""},
        {"id": "voz", "ok": bool(contas_ok or colecoes), "contas": contas_ok, "colecoes": colecoes[:6],
         "manchete": m_voz, "nota": nota_filtro},
        {"id": "momento", "ok": por_semana[w] >= 5, "tipo": "semana", "semanas": normaliza(por_semana), "pico_idx": w,
         "manchete": f"A semana de {interv}.", "temas": [],
         "detalhe": f"{fmt(por_semana[w])} posts {verbo} em 7 dias · {str(round(por_semana[w] / (n / 52), 1)).replace('.', ',')}× a média",
         "nota": "pico conferido pelos guardrails"},
        {"id": "personalidade", "ok": True, "nome": nome, "tagline": tag, "traits": traits, "porque": porque},
        {"id": "resumo", "ok": True, "tiles": [[verbo.capitalize(), fmt(n)], ["Horário", h], ["Obsessão", destaque], ["Perfil", nome]],
         "hashtag": "#MeuAnoEmStories"},
    ]
    retro = {"versao": 1, "fonte": "instagram", "mood": "curadoria", "modo": "vitrine", "ano": ano,
             "titulo": "Seu feed", "pessoas": 1, "slots": slots, "guardrails": rel.como_dict(politica)}
    gr.auditar(retro, politica)
    return retro
