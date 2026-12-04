"""Retrospectiva da agenda de contatos (mood "agenda").

Regra de ouro: nenhum contato aparece. Só contagens por categoria fixa
(família, serviços, trabalho...), estados pelo DDD e meses de aniversário.
"""

from __future__ import annotations

import re
from collections import Counter

from .. import guardrails as gr
from .comum import s
from .texto import MESES, emojis, fmt, normaliza

DDD = {}
for uf, ddds in {
    "SP": "11 12 13 14 15 16 17 18 19", "RJ": "21 22 24", "ES": "27 28", "MG": "31 32 33 34 35 37 38",
    "PR": "41 42 43 44 45 46", "SC": "47 48 49", "RS": "51 53 54 55", "DF": "61", "GO": "62 64", "TO": "63",
    "MT": "65 66", "MS": "67", "AC": "68", "RO": "69", "BA": "71 73 74 75 77", "SE": "79", "PE": "81 87",
    "AL": "82", "PB": "83", "RN": "84", "CE": "85 88", "PI": "86 89", "PA": "91 93 94", "AM": "92 97",
    "RR": "95", "AP": "96", "MA": "98 99",
}.items():
    for d in ddds.split():
        DDD[d] = uf

UF_NOME = {"SP": "São Paulo", "RJ": "no Rio de Janeiro", "ES": "no Espírito Santo", "MG": "Minas Gerais",
           "PR": "no Paraná", "SC": "Santa Catarina", "RS": "no Rio Grande do Sul", "DF": "Brasília", "GO": "Goiás",
           "TO": "Tocantins", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "AC": "no Acre", "RO": "Rondônia",
           "BA": "na Bahia", "SE": "Sergipe", "PE": "Pernambuco", "AL": "Alagoas", "PB": "na Paraíba",
           "RN": "no Rio Grande do Norte", "CE": "no Ceará", "PI": "no Piauí", "PA": "no Pará", "AM": "no Amazonas",
           "RR": "Roraima", "AP": "no Amapá", "MA": "no Maranhão"}

CATEGORIAS = [
    ("familia", "👵", "família", r"\b(m[aã]e|mam[aã]e|mainha|pai|papai|painho|v[oó]|vov[oó]|av[oó]|tia|tio|prima|primo|irm[aã]o?|cunhad[oa]|sogr[oa]|sobrinh[oa]|madrinha|padrinho|afilhad[oa]|esposa|marido|amor|moz[aã]o)\b"),
    ("servicos", "🔧", "serviços", r"\b(pedreiro|eletricista|encanador|diarista|faxina|manicure|unhas?|cabelo|cabeleireir[oa]|barbeir[oa]|mec[aâ]nic[oa]|dentista|m[eé]dic[oa]|dr|dra|doutor[a]?|advogad[oa]|contador[a]?|uber|motoboy|t[aá]xi|frete|entregas?|pizza\w*|delivery|g[aá]s|[aá]gua|chaveiro|vidraceiro|pintor|marceneiro|jardineiro|personal|nutri\w*|psic[oó]\w*|fisio\w*|vet\w*|imobili[aá]ria|corretor[a]?|farm[aá]cia|padaria|a[cç]ougue|mercado|borracheiro|costureira|eletrica|marido de aluguel)\b"),
    ("trabalho", "💼", "trabalho", r"\b(trabalho|trampo|firma|empresa|escrit[oó]rio|rh|chefe|cliente|fornecedor|comercial|financeiro|suporte|ti)\b"),
    ("role", "🎉", "rolê e estudos", r"\b(balada|festa|academia|crossfit|futebol|fut|bar|rol[eê]|show|facul\w*|faculdade|escola|col[eé]gio|curso|ingl[eê]s|turma|time|v[oô]lei|basquete|bike|corrida)\b"),
]
MISTERIO = re.compile(r"(\?|n[aã]o atender|n[aã]o sei|desconhecid|golpe|spam|teste|sem nome|^\W*$|^.$)", re.I)


def _uf(tel: str):
    tel = tel.strip()
    d = re.sub(r"\D", "", tel)
    if tel.startswith("+") and not tel.startswith("+55"):
        return "exterior"
    if d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    if d.startswith("0") and len(d) >= 11:
        d = d[3:] if len(d) >= 13 else d[1:]
    if len(d) in (10, 11):
        return DDD.get(d[:2])
    if len(d) in (8, 9):
        return "sem DDD"
    return None


def analisar(contatos, *, ano=None, politica=None) -> dict:
    politica = politica or gr.Politica()
    rel = gr.Relatorio()
    contatos = [c for c in contatos if c.nome or c.telefones]
    n = len(contatos)
    if n < 20:
        raise ValueError(f"Só {n} contatos. É pouco para uma retrospectiva (mínimo: 20).")
    rel.mensagens_analisadas = n
    ano = ano or 2026

    ufs, cats, primeiros, emj = Counter(), Counter(), Counter(), Counter()
    por_mes = [0] * 12
    sem_nome = com_emoji = com_aniv = com_empresa = misterio = 0
    vistos, repetidos = set(), 0
    for c in contatos:
        tels = [re.sub(r"\D", "", t)[-9:] for t in c.telefones if re.sub(r"\D", "", t)]
        for t in tels:
            if t in vistos:
                repetidos += 1
            vistos.add(t)
        if c.telefones:
            uf = _uf(c.telefones[0])
            if uf:
                ufs[uf] += 1
        nome = c.nome.strip()
        if not nome or re.fullmatch(r"[\d\s+()\-.]+", nome):
            sem_nome += 1
            continue
        e = emojis(nome)
        if e:
            com_emoji += 1
            for x in e:
                cat = gr.categoria_emoji(x)
                if not (cat and cat in politica.fora_dos_tops):
                    emj[x] += 1
        if c.aniversario:
            com_aniv += 1
            por_mes[c.aniversario.month - 1] += 1
        if c.empresa:
            com_empresa += 1
        if MISTERIO.search(nome):
            misterio += 1
        sens = gr.categorias(nome) & politica.fora_dos_tops
        if sens:
            rel.conta(sens)
            rel.mensagens_fora_dos_tops += 1
            continue  # apelidos ofensivos não entram em nenhuma categoria
        low = nome.lower()
        achou = False
        for chave, _, _, rx in CATEGORIAS:
            if re.search(rx, low):
                cats[chave] += 1
                achou = True
                break
        if not achou and c.empresa:
            cats["trabalho"] += 1
        p = gr.canon_token(nome.split()[0])
        if len(p) >= 3 and not gr.categoria_token(p):
            primeiros[nome.split()[0].strip().title()] += 1

    # nomes: só o mais comum, só se for bem comum (>= 3), e nunca sobrenome
    top_nome = None
    if primeiros:
        nm, k = primeiros.most_common(1)[0]
        if k >= 3 and re.fullmatch(r"[A-Za-zÀ-ÿ]+", nm):
            top_nome = (nm, k)

    uf_top = [u for u, _ in ufs.most_common() if u in UF_NOME]
    n_estados = len([u for u in ufs if u in UF_NOME])
    cats_lista = [[emo, rot, cats[k]] for k, emo, rot, _ in CATEGORIAS if cats[k]]
    cats_lista.sort(key=lambda x: -x[2])
    if misterio:
        cats_lista.append(["❓", "mistérios", misterio])

    f = {k: cats[k] / n for k in ("familia", "servicos", "trabalho", "role")}
    f["misterio"] = (misterio + sem_nome) / n
    sc = {
        "a agenda-família": (s(f["familia"], .02, .15), "Família", "Meio mundo aqui é tia, primo ou vó."),
        "a agenda resolve-tudo": (s(f["servicos"], .02, .15), "Serviços", "Tem um contato para cada problema."),
        "a agenda-networking": (s(f["trabalho"] + com_empresa / n, .03, .25), "Trabalho", "Um cartão de visitas em cada contato."),
        "a agenda-mistério": (s(f["misterio"], .02, .15), "Mistério", "Quem é “João Não Atender”?"),
    }
    melhor = max(sc, key=lambda k: sc[k][0])
    traits = sorted([[v[1], max(8, min(99, v[0]))] for v in sc.values()], key=lambda x: -x[1])[:3]
    porque = {
        "a agenda-família": f"{fmt(cats['familia'])} contatos salvos como família",
        "a agenda resolve-tudo": f"{fmt(cats['servicos'])} contatos de serviço: do pedreiro ao dentista",
        "a agenda-networking": f"{fmt(cats['trabalho'])} contatos de trabalho · {fmt(com_empresa)} com empresa",
        "a agenda-mistério": f"{fmt(misterio + sem_nome)} contatos sem nome ou com nome-enigma",
    }[melhor]

    mes_pico = max(range(12), key=lambda m: por_mes[m])
    est = UF_NOME.get(uf_top[0], uf_top[0]) if uf_top else None
    m_geo = (f"Sua agenda mora {'em ' if not est.startswith(('no ', 'na ')) else ''}{est}." if est else "Sua agenda não tem endereço fixo.")
    if top_nome:
        m_voz = f"Você tem *{top_nome[1]}* contatos chamados {top_nome[0]}."
    elif cats_lista:
        m_voz = f"*{fmt(cats_lista[0][2])}* contatos salvos como {cats_lista[0][1]}."
    else:
        m_voz = "Cada contato, um apelido."
    destaque = cats_lista[0][1] if cats_lista else "—"

    slots = [
        {"id": "abertura", "ok": True, "pessoas": n, "periodo": "sem nomes, sem números, só padrões",
         "marquee": "Agenda ✷", "manchete": f"Sua agenda tem *{fmt(n)}* contatos."},
        {"id": "numero", "ok": True, "total": n, "unidade": "contatos",
         "ledger": [[fmt(com_aniv), "com aniversário"], [fmt(com_emoji), "com emoji no nome"],
                    [fmt(sem_nome), "só o número"], [fmt(repetidos), "números repetidos"]]},
        {"id": "ritmo", "ok": bool(uf_top), "tipo": "geo", "ufs": [[u, ufs[u]] for u in uf_top[:6]],
         "ufs_norm": normaliza([ufs[u] for u in uf_top[:6]]), "n_estados": n_estados,
         "exterior": ufs.get("exterior", 0), "manchete": m_geo,
         "nota": f"{n_estados} estados pelo DDD" + (f" · {ufs['exterior']} do exterior" if ufs.get("exterior") else "")},
        {"id": "voz", "ok": bool(cats_lista or emj), "categorias": cats_lista[:5], "emojis": emj.most_common(5),
         "manchete": m_voz, "nota": "nenhum contato é identificado: só categorias"},
        {"id": "momento", "ok": com_aniv >= 5, "tipo": "meses", "meses": normaliza(por_mes), "pico_idx": mes_pico,
         "manchete": f"{MESES[mes_pico].capitalize()} é o mês do bolo.", "detalhe": f"{por_mes[mes_pico]} aniversários num mês só.",
         "temas": [], "nota": f"{fmt(com_aniv)} contatos com aniversário salvo"},
        {"id": "personalidade", "ok": True, "nome": melhor, "tagline": sc[melhor][2], "traits": traits, "porque": porque},
        {"id": "resumo", "ok": True, "tiles": [["Contatos", fmt(n)], ["Estado", uf_top[0] if uf_top else "—"],
                                                ["Destaque", destaque], ["Perfil", melhor.split(" ", 1)[-1]]],
         "hashtag": "#MinhaAgendaEmStories"},
    ]
    retro = {"versao": 1, "fonte": "contatos", "mood": "agenda", "modo": "vitrine", "ano": ano,
             "titulo": "Sua agenda", "pessoas": n, "slots": slots, "guardrails": rel.como_dict(politica)}
    gr.auditar(retro, politica)
    return retro
