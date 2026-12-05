"""Agregados determinísticos. Nada aqui usa modelo de linguagem."""
from __future__ import annotations

import math
from collections import Counter
from statistics import median

from .temas import descobrir


def pct(a, b):
    return round(100 * a / b, 1) if b else 0.0


def _melhor_trimestre(meses: dict):
    """Maior soma de 3 meses consecutivos do calendário."""
    if not meses:
        return None
    ks = sorted(meses)
    y0, m0 = map(int, ks[0].split("-")); y1, m1 = map(int, ks[-1].split("-"))
    seq, y, m = [], y0, m0
    while (y, m) <= (y1, m1):
        seq.append(meses.get(f"{y:04d}-{m:02d}", 0))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    if len(seq) < 3:
        return None
    best = max(range(len(seq) - 2), key=lambda i: sum(seq[i:i + 3]))
    ini = best + m0 - 1
    return {"inicio": f"{y0 + ini // 12:04d}-{ini % 12 + 1:02d}", "posts": sum(seq[best:best + 3])}


def calcular(posts, cfg, rotulos=None, ano=None) -> dict:
    n = len(posts)
    d = descobrir(posts, cfg, rotulos)
    temas, atrib = d["temas"], d["atribuicao"]
    ct = Counter(a if isinstance(a, int) else a for a in atrib)
    tematicos = sum(ct[i] for i in range(len(temas)))
    datas = [p.quando for p in posts if p.quando]
    if ano is None and datas:
        ano = max(x.year for x in datas)

    meses = Counter(x.strftime("%Y-%m") for x in datas)
    com_hora = [p for p in posts if p.quando and p.tem_hora]
    horas = Counter(p.quando.hour for p in com_hora)
    dias = Counter(x.weekday() for x in datas)
    noite = sum(v for h, v in horas.items() if h >= 22 or h < 5)

    fmt = Counter(p.formato for p in posts)
    criadores = Counter(p.criador for p in posts if p.criador)
    curt = sorted((p.curtidas for p in posts if p.curtidas is not None), reverse=True)

    hashtags = Counter(k for c in d["originais"] for k in c)
    probs = [ct[i] / tematicos for i in range(len(temas)) if tematicos and ct[i]]
    n_ef = math.exp(-sum(p * math.log(p) for p in probs)) if probs else 0.0

    # liderança por metade do período (por data)
    fases = None
    if len(datas) >= 2:
        corte = median(sorted(x.toordinal() for x in datas))
        metade = ([], [])
        for p, a in zip(posts, atrib):
            if p.quando and isinstance(a, int):
                metade[0 if p.quando.toordinal() <= corte else 1].append(a)
        fases = []
        for m in metade:
            c = Counter(m)
            fases.append({"posts_tematicos": len(m), "lider": c.most_common(1)[0][0] if c else None,
                          "lider_posts": c.most_common(1)[0][1] if c else 0,
                          "por_tema": {int(k): v for k, v in c.items()}})

    top_t = sorted(((i, ct[i]) for i in range(len(temas))), key=lambda x: -x[1])
    return {
        "total": n,
        "ano": ano,
        "criados_fora_do_ano": sum(1 for x in datas if x.year != ano),
        "sem_data": n - len(datas),
        "formato": dict(fmt.most_common()),
        "mes": dict(sorted(meses.items())),
        "melhor_trimestre": _melhor_trimestre(meses),
        "dia_da_semana": {int(k): v for k, v in sorted(dias.items())},
        "com_hora": len(com_hora),
        "hora": dict(sorted(horas.items())),
        "noite_pct": pct(noite, len(com_hora)),
        "temas": [{**t, "pct": pct(t["posts"], n)} for t in temas],
        "tematicos": tematicos,
        "tematicos_pct": pct(tematicos, n),
        "misto": ct["misto"], "sem_tema": ct["sem_tema"], "sem_sinal": ct["sem_sinal"],
        "misto_pct": pct(ct["misto"], n), "sem_tema_pct": pct(ct["sem_tema"], n), "sem_sinal_pct": pct(ct["sem_sinal"], n),
        "revisar_temas": pct(ct["misto"] + ct["sem_tema"], n) > cfg["descoberta_acima_pct"],
        "n_efetivo_temas": round(n_ef, 2),
        "top_temas": [{"indice": i, "posts": v} for i, v in top_t],
        "fases": fases,
        "criadores_distintos": len(criadores),
        "criador_1_posts": criadores.most_common(1)[0][1] if criadores else 0,
        "posts_com_hashtag": sum(1 for c in d["originais"] if c),
        "hashtags_top": [[k, v] for k, v in sorted(hashtags.items(), key=lambda kv: (-kv[1], kv[0]))[:30]],
        "curtidas_disponiveis": len(curt),
        "curtidas_top": curt[:10],
        "curtidas_mediana": curt[len(curt) // 2] if curt else None,
        "_atribuicao": atrib,
        "_conjuntos": d["conjuntos"],
    }
