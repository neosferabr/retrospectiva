"""Diagnóstico: entende o arquivo e o contexto do grupo ANTES de gerar.

Duas etapas, nesta ordem:

1. Inspeção do arquivo (sem ler conversa nenhuma): tamanho, o que tem dentro do
   zip, quanto de texto e quanto de mídia. Arquivos grandes demais, ou zips com
   cara de "bomba" (texto que infla absurdamente), são recusados aqui, antes de
   qualquer leitura.
2. Leitura do contexto (local, só agregados): quantas mensagens e pessoas, que
   período, que mood parece, quanto do grupo é tema sensível, em que idioma.
   Daí saem recomendações: mood, modo, ano, o que liberar e o que esperar.

Nada do que sai daqui contém mensagem, nome ou termo: só números e rótulos.
"""

from __future__ import annotations

import zipfile
from collections import Counter
from pathlib import Path

from . import guardrails as gr

MB = 1024 * 1024
LIMITE_TEXTO = 200 * MB        # texto da conversa, descompactado
LIMITE_INFLACAO = 150          # razão descompactado/compactado para desconfiar de zip-bomba
LIMITE_MENSAGENS = 2_000_000   # acima disso, recomenda escolher um ano
MIDIA_EXT = {
    "foto": (".jpg", ".jpeg", ".png", ".heic", ".gif"),
    "vídeo": (".mp4", ".mov", ".3gp", ".avi"),
    "áudio": (".opus", ".m4a", ".mp3", ".aac", ".ogg"),
    "figurinha": (".webp",),
    "documento": (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"),
}

_PT = {"de", "que", "nao", "pra", "voce", "com", "uma", "tambem", "isso", "mais", "esta", "tudo", "gente", "obrigado"}
_EN = {"the", "and", "you", "that", "with", "this", "have", "for", "are", "what", "just", "thanks", "will"}


class ArquivoRecusado(ValueError):
    """O arquivo não deve ser processado (grande demais, suspeito ou vazio)."""


def _mb(n: int) -> float:
    return round(n / MB, 1)


def inspecionar_arquivo(caminho: Path) -> dict:
    """Olha só a embalagem: tamanhos e nomes dos arquivos, nunca o conteúdo."""
    caminho = Path(caminho)
    info = {"arquivo_mb": _mb(caminho.stat().st_size), "tipo": caminho.suffix.lower().lstrip(".") or "?",
            "texto_mb": None, "midias_no_zip": {}, "midia_mb": 0.0, "avisos": []}
    if caminho.suffix.lower() != ".zip":
        info["texto_mb"] = info["arquivo_mb"]
        texto_bytes = caminho.stat().st_size
    else:
        try:
            z = zipfile.ZipFile(caminho)
        except zipfile.BadZipFile:
            raise ArquivoRecusado("O .zip está corrompido ou incompleto. Exporte a conversa de novo.")
        with z:
            itens = [i for i in z.infolist() if not i.is_dir()]
            txts = [i for i in itens if i.filename.lower().endswith(".txt")]
            if not txts:
                raise ArquivoRecusado("Não há conversa (.txt) dentro do zip. Confira se é a exportação do WhatsApp.")
            txts.sort(key=lambda i: (not i.filename.endswith("_chat.txt"), len(i.filename)))
            chat = txts[0]
            texto_bytes = chat.file_size
            info["texto_mb"] = _mb(chat.file_size)
            if chat.compress_size and chat.file_size > 20 * MB and chat.file_size / chat.compress_size > LIMITE_INFLACAO:
                raise ArquivoRecusado("O texto dentro do zip infla de um jeito anormal. Por segurança, não vamos abrir.")
            midias = Counter()
            midia_bytes = 0
            for i in itens:
                if i is chat:
                    continue
                nome = i.filename.lower()
                tipo = next((k for k, ext in MIDIA_EXT.items() if nome.endswith(ext)), "outro")
                midias[tipo] += 1
                midia_bytes += i.file_size
            info["midias_no_zip"] = dict(midias.most_common())
            info["midia_mb"] = _mb(midia_bytes)
            if midia_bytes > 20 * MB:
                info["avisos"].append(
                    f"O zip tem {_mb(midia_bytes)} MB de mídia que a Retrospectiva não abre (só o texto importa). "
                    "Da próxima vez, exporte \"Sem mídia\": fica bem menor.")
    if texto_bytes > LIMITE_TEXTO:
        raise ArquivoRecusado(
            f"A conversa tem {_mb(texto_bytes)} MB de texto, acima do limite de {_mb(LIMITE_TEXTO)} MB. "
            "Exporte um grupo menor ou um período mais curto.")
    if texto_bytes == 0:
        raise ArquivoRecusado("A conversa está vazia.")
    return info


def _idioma(msgs) -> str:
    pt = en = 0
    for m in msgs[:5000]:
        for t in gr.canon_texto(m.texto).split():
            pt += t in _PT
            en += t in _EN
    if pt + en < 30:
        return "indefinido"
    return "português" if pt >= en else "inglês"


def diagnosticar_whatsapp(caminho: Path, ano: int | None = None) -> dict:
    from .analise.whatsapp import PISTAS, _ano_padrao, detectar_mood
    from .analise.texto import canon_token, tokens
    from .parsers import whatsapp as ps

    arq = inspecionar_arquivo(caminho)
    msgs = ps.ler(caminho)
    if not msgs:
        raise ArquivoRecusado("Nenhuma mensagem reconhecida. Confira se o arquivo é a exportação do WhatsApp.")

    por_ano = Counter(m.quando.year for m in msgs)
    ano = ano or _ano_padrao(msgs)
    doano = [m for m in msgs if m.quando.year == ano and m.tipo not in ("apagada", "ligacao")]
    autores = Counter(m.autor for m in doano)
    pessoas = len(autores)
    dias = {m.quando.date() for m in doano}
    tipos = Counter(m.tipo for m in doano)
    textos = [m for m in doano if m.tipo == "texto"]

    # temas sensíveis, por mensagem (só contagens)
    cats = Counter()
    sensiveis = 0
    semanas_luto = Counter()
    semanas = Counter()
    politica = gr.Politica()
    for m in textos:
        c = gr.categorias(m.texto)
        sem = m.quando.isocalendar()[1]
        semanas[sem] += 1
        if c:
            cats.update(c)
            if c & politica.fora_dos_tops:
                sensiveis += 1
            if "saude_luto" in c:
                semanas_luto[sem] += 1
    n_txt = max(len(textos), 1)
    pct = {gr.ROTULOS[k]: round(v * 100 / n_txt, 1) for k, v in cats.most_common()}
    semanas_delicadas = sum(1 for s, v in semanas_luto.items() if v / max(semanas[s], 1) > .02)

    # pistas de contexto (por mil palavras)
    cont = Counter()
    palavras = 0
    for m in textos[:20000]:
        for t in tokens(m.texto):
            palavras += 1
            c = canon_token(t)
            for mood, p in PISTAS.items():
                cont[mood] += c in p
    pistas = {k: round(v * 1000 / max(palavras, 1), 1) for k, v in cont.items()}
    mood = detectar_mood(doano, pessoas) if doano else None
    idioma = _idioma(textos)

    # viabilidade e recomendações
    total = len(doano)
    recs, avisos = [], list(arq["avisos"])
    if total < 30:
        viavel, motivo = False, f"só {total} mensagens em {ano} (mínimo: 30)"
    else:
        viavel, motivo = True, "ok"
    if 30 <= total < 300 or (total >= 30 and len(dias) < 30):
        avisos.append("Pouca conversa: os stories de ritmo e de momento vão ser pulados.")
    if len(msgs) > LIMITE_MENSAGENS:
        avisos.append(f"Conversa muito longa ({len(msgs):,} mensagens). Considere gerar um ano por vez com --ano.")
    if len(por_ano) > 1:
        recs.append(f"A conversa cobre {len(por_ano)} anos; a retrospectiva usa {ano}. Para outro, use --ano.")
    if idioma == "inglês":
        avisos.append("A conversa parece estar em inglês. Os filtros são feitos para português e vão pegar menos.")
    modo = "vitrine"
    perto = sorted((k for k, v in pistas.items() if 1.5 <= v <= 3 and k != mood), key=lambda k: -pistas[k])
    confianca = "alta" if mood == "dupla" or pessoas >= 40 or max(pistas.values(), default=0) > 3 else "media"
    if perto and mood in ("galera",):
        confianca = "baixa"
        recs.append(f"Contexto ambíguo: o grupo parece {mood}, mas tem pistas de {perto[0]}. "
                    f"Se for o caso, gere com --mood {perto[0]}.")
    if mood == "comunidade":
        recs.append("Grupo grande ou de vizinhança: o modo será sempre vitrine, sem nomes.")
    elif mood in ("familia", "galera", "dupla"):
        recs.append("Para postar: modo vitrine. Para mandar no próprio grupo: --modo grupo (combine com o grupo antes).")
    elif mood == "trabalho":
        recs.append("Trabalho nunca mostra métrica individual. Confira se o grupo não tem informação confidencial de cliente.")
    if cats.get("religiao", 0) / n_txt > .02:
        recs.append("Religião aparece bastante (ex.: amém). Se for parte da identidade do grupo, use --liberar religiao.")
    if cats.get("alcool", 0) / n_txt > .02:
        recs.append("Bebida aparece bastante. Se fizer sentido para o grupo, use --liberar alcool.")
    if sensiveis / n_txt > .3:
        avisos.append(f"{round(sensiveis * 100 / n_txt)}% das mensagens de texto tocam temas sensíveis e ficam fora dos tops. "
                      "Os stories de voz podem ficar mais curtos.")
    dominante = gr.tema_dominante(dict(cats), len(textos))
    if dominante:
        viavel, motivo = False, (f"a conversa gira em torno de {gr.ROTULOS[dominante]}; uma retrospectiva revelaria "
                                 "algo sensível sobre quem participa (não é liberável)")
    if cats.get("religiao", 0) / n_txt > .15:
        avisos.append("O grupo parece ser religioso. Mesmo sem nomes, postar revela a fé de quem participa: "
                      "prefira mandar só no próprio grupo.")
    if semanas_delicadas:
        avisos.append(f"{semanas_delicadas} semana(s) com sinais de luto ou saúde: nenhuma delas vira \"o momento do ano\".")

    return {
        "fonte": "whatsapp",
        "viavel": viavel,
        "motivo": motivo,
        "arquivo": arq,
        "conversa": {
            "mensagens_total": len(msgs),
            "mensagens_por_ano": dict(sorted(por_ano.items())),
            "ano": ano,
            "mensagens_no_ano": total,
            "pessoas": pessoas,
            "dias_ativos": len(dias),
            "media_por_dia_ativo": round(total / max(len(dias), 1), 1),
            "primeira": min(m.quando for m in msgs).date().isoformat(),
            "ultima": max(m.quando for m in msgs).date().isoformat(),
            "tipos": dict(tipos.most_common()),
            "idioma": idioma,
        },
        "contexto": {"mood_sugerido": mood, "confianca": confianca, "pistas_por_mil_palavras": pistas,
                     "modo_sugerido": modo},
        "temas_sensiveis": {
            "mensagens_fora_dos_tops_pct": round(sensiveis * 100 / n_txt, 1),
            "por_categoria_pct": pct,
            "semanas_delicadas": semanas_delicadas,
            "tema_dominante": gr.ROTULOS[dominante] if dominante else None,
        },
        "recomendacoes": recs,
        "avisos": avisos,
    }


def resumo(d: dict) -> str:
    a, c, t = d["arquivo"], d["conversa"], d["temas_sensiveis"]
    ln = [f"Arquivo: {a['arquivo_mb']} MB ({a['tipo']}) · texto da conversa: {a['texto_mb']} MB"]
    if a["midias_no_zip"]:
        ln.append("Mídia no zip (não é aberta): " + ", ".join(f"{v} {k}" for k, v in a["midias_no_zip"].items())
                  + f" · {a['midia_mb']} MB")
    anos = " · ".join(f"{k}: {v:,}".replace(",", ".") for k, v in c["mensagens_por_ano"].items())
    ln += [
        f"Período: {c['primeira']} a {c['ultima']} ({anos})",
        f"Ano escolhido: {c['ano']} · {c['mensagens_no_ano']:,} mensagens · {c['pessoas']} pessoas · "
        f"{c['dias_ativos']} dias ativos · {c['media_por_dia_ativo']} por dia".replace(",", "."),
        f"Idioma: {c['idioma']} · tipos: " + ", ".join(f"{k} {v}" for k, v in c["tipos"].items()),
        f"Contexto: mood sugerido {d['contexto']['mood_sugerido']} (confiança {d['contexto']['confianca']}) · pistas por mil palavras: "
        + ", ".join(f"{k} {v}" for k, v in d["contexto"]["pistas_por_mil_palavras"].items()),
        f"Temas sensíveis: {t['mensagens_fora_dos_tops_pct']}% das mensagens ficam fora dos tops"
        + (" (" + ", ".join(f"{k} {v}%" for k, v in list(t["por_categoria_pct"].items())[:6]) + ")" if t["por_categoria_pct"] else ""),
        f"Dá para gerar? {'sim' if d['viavel'] else 'não: ' + d['motivo']}",
    ]
    for r in d["recomendacoes"]:
        ln.append(f"  → {r}")
    for w in d["avisos"]:
        ln.append(f"  ! {w}")
    return "\n".join(ln)
