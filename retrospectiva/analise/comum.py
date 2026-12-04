"""Peças compartilhadas pelos analisadores."""

from __future__ import annotations

from collections import Counter

from .. import guardrails as gr
from .texto import STOPWORDS, canon_token, eh_risada, emojis, tokens

# palavras de função que, sozinhas, não fazem um bordão
FUNCAO = {"de", "que", "o", "a", "e", "do", "da", "no", "na", "pra", "eu", "vc", "voce", "nao", "se", "em",
          "um", "uma", "com", "por", "mais", "mas", "isso", "ta", "ja", "me", "te", "ele", "ela", "os", "as", "q",
          "to", "so", "nem", "ai", "la", "foi", "tem", "pro", "ne", "sim", "tb", "tbm", "aqui", "esse", "essa"}


# frases-ritual que valem mesmo sendo feitas de palavras comuns
RITUAIS = {"bom dia", "boa noite", "boa tarde", "to indo", "to chegando", "ja cheguei", "bom dia gente",
           "bom dia familia", "bom dia time", "bom dia vizinhos", "boa noite gente", "quem vai", "que horas"}


def s(x, lo, hi) -> int:
    """Escala x de [lo, hi] para 0..100."""
    if hi == lo:
        return 0
    return int(round(max(0.0, min(1.0, (x - lo) / (hi - lo))) * 100))


class Vocabulario:
    """Conta palavras, frases e emojis só de mensagens que passaram nos guardrails.

    Anonimato mínimo (k): uma palavra, frase ou emoji só pode virar destaque se
    foi usado por pelo menos `k` pessoas diferentes. Assim o "bordão do ano"
    nunca é o cacoete de uma pessoa só, nem um assunto que só ela trouxe.
    """

    def __init__(self, protegidos: set, politica: gr.Politica, relatorio: gr.Relatorio, k: int = 1):
        self.k = max(1, k)
        self._quem = {}  # item -> set de autores (para de crescer ao chegar em k)
        self.protegidos = protegidos
        self.politica = politica
        self.rel = relatorio
        self.palavras = Counter()
        self.forma = {}  # canônico -> Counter de grafias
        self.frases = Counter()
        self.emojis = Counter()
        self.risadas = 0
        self.formas_risada = Counter()

    def _ok(self, c: str) -> bool:
        if len(c) < 3 or c in STOPWORDS or c in self.protegidos:
            return False
        cat = gr.categoria_token(c)
        if cat:
            if cat in self.politica.fora_dos_tops:
                self.rel.termos_unicos_bloqueados.add(c)
                return False
        return True

    def _marca(self, item, autor):
        if autor is None or self.k == 1:
            return
        q = self._quem.setdefault(item, set())
        if len(q) < self.k:
            q.add(autor)

    def compartilhado(self, item) -> bool:
        return self.k == 1 or len(self._quem.get(item, ())) >= self.k

    def adiciona(self, texto: str, autor=None):
        toks = tokens(texto)
        seq = []
        for t in toks:
            if eh_risada(t):
                self.risadas += 1
                tl = t.lower()
                self.formas_risada["kkkk" if tl.startswith("k") else "hahaha" if tl.startswith("h") else "rsrs" if tl.startswith("r") else tl[:6]] += 1
                seq.append(None)
                continue
            c = canon_token(t)
            if c in self.protegidos:
                self.rel.nomes_protegidos += 1
                seq.append(None)
                continue
            seq.append(c)
            self.forma.setdefault(c, Counter())[t.lower()] += 1
            if self._ok(c):
                self.palavras[c] += 1
                self._marca(c, autor)
        for n in (2, 3):
            for i in range(len(seq) - n + 1):
                jan = seq[i:i + n]
                if None in jan or any(len(x) < 2 for x in jan):
                    continue
                frase = " ".join(jan)
                if frase not in RITUAIS:
                    if jan[0] in FUNCAO or jan[-1] in FUNCAO:
                        continue
                    if jan[0] in STOPWORDS and jan[-1] in STOPWORDS:
                        continue
                if any(gr.categoria_token(x) in self.politica.fora_dos_tops for x in jan):
                    continue
                self.frases[frase] += 1
                self._marca(("f", frase), autor)
        for e in emojis(texto):
            cat = gr.categoria_emoji(e)
            if cat and cat in self.politica.fora_dos_tops:
                continue
            self.emojis[e] += 1
            self._marca(("e", e), autor)

    def individuais(self) -> int:
        """Quantos itens frequentes ficaram de fora por serem de uma pessoa só (ou poucas)."""
        if self.k == 1:
            return 0
        tops = [c for c, _ in self.palavras.most_common(30)] + [("f", f) for f, _ in self.frases.most_common(30)]
        return sum(1 for x in tops if not self.compartilhado(x))

    def grafia(self, c: str) -> str:
        f = self.forma.get(c)
        return f.most_common(1)[0][0] if f else c

    def grafia_frase(self, frase: str) -> str:
        return " ".join(self.grafia(p) for p in frase.split())

    def top_palavras(self, n=5):
        res = []
        for c, k in self.palavras.most_common(n * 20):
            if self.compartilhado(c):
                res.append((self.grafia(c), k))
                if len(res) >= n:
                    break
        return res

    def top_frases(self, n=5, minimo=3):
        res = []
        usadas = set()
        for f, k in self.frases.most_common(200):
            if k < minimo:
                break
            if not self.compartilhado(("f", f)):
                continue
            # evita repetir "bom dia" e "bom dia gente" ao mesmo tempo
            if any(f in u or u in f for u in usadas):
                continue
            usadas.add(f)
            res.append((self.grafia_frase(f), k))
            if len(res) >= n:
                break
        return res

    def top_emojis(self, n=5):
        # emojis antigos (❤ ☀) precisam do seletor de variação para não virar texto
        sel = [(e, k) for e, k in self.emojis.most_common(n * 10) if self.compartilhado(("e", e))][:n]
        return [(e + "\ufe0f" if ord(e[0]) < 0x1F000 else e, k) for e, k in sel]

    def risada(self):
        if not self.formas_risada:
            return None
        return self.formas_risada.most_common(1)[0][0]
