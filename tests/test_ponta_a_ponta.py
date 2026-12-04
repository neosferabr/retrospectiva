"""Roda o pipeline inteiro nos exemplos fictícios e confere as promessas do projeto."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from retrospectiva import guardrails as gr
from retrospectiva.analise import whatsapp as an
from retrospectiva.parsers import whatsapp as ps
from retrospectiva.render import html

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "exemplos" / "dados"


def setUpModule():
    if not (DADOS / "contatos-exemplo.vcf").exists():
        subprocess.run([sys.executable, str(RAIZ / "exemplos" / "gerar_exemplos.py")], check=True)


def texto_visivel(retro):
    return json.dumps({k: v for k, v in retro.items() if k != "guardrails"}, ensure_ascii=False).lower()


class TestPontaAPonta(unittest.TestCase):
    def _wa(self, nome, **kw):
        msgs = ps.ler(DADOS / f"Conversa do WhatsApp com {nome}.txt")
        return an.analisar(msgs, nome_grupo=nome, **kw)

    def test_moods_detectados(self):
        esperado = {"Os Brabos": "galera", "Família Souza": "familia", "Time Produto": "trabalho",
                    "Ana e Bia": "dupla", "Edifício Jacarandá": "comunidade"}
        for nome, mood in esperado.items():
            self.assertEqual(self._wa(nome)["mood"], mood, nome)

    def test_nada_sensivel_na_tela(self):
        for nome in ("Os Brabos", "Família Souza", "Time Produto", "Ana e Bia", "Edifício Jacarandá"):
            vis = texto_visivel(self._wa(nome))
            for proibido in ("porra", "pqp", "bolsonaro", "lula", "eleição", "nudes", "cerveja", "idiota",
                             "gordo", "98765", "exemplo.com", "velório", "faleceu", "fofoca", "acme", "falcon"):
                self.assertNotIn(proibido, vis, f"{nome}: {proibido}")

    def test_vitrine_sem_nomes(self):
        vis = texto_visivel(self._wa("Os Brabos", modo="vitrine"))
        for n in ("duda", "léo", "rafa", "gabi", "thiago", "nina", "caio", "brabos"):
            self.assertNotIn(n, vis)

    def test_grupo_mostra_primeiro_nome(self):
        r = self._wa("Os Brabos", modo="grupo")
        self.assertEqual(r["titulo"], "Os Brabos")
        ritmo = next(s for s in r["slots"] if s["id"] == "ritmo")
        self.assertTrue(ritmo["nota"])

    def test_comunidade_forca_vitrine(self):
        self.assertEqual(self._wa("Edifício Jacarandá", modo="grupo")["modo"], "vitrine")

    def test_pico_de_luto_e_pulado(self):
        r = self._wa("Família Souza")
        mom = next(s for s in r["slots"] if s["id"] == "momento")
        self.assertEqual(mom["pico_idx"], 28)  # a semana do churrasco, não a do luto (semana 10)
        self.assertIn("pulado por cuidado", mom["nota"])

    def test_religiao_liberavel(self):
        fechado = self._wa("Família Souza")
        aberto = self._wa("Família Souza", politica=gr.Politica.de(["religiao"]))
        self.assertNotIn("deus", texto_visivel(fechado))
        self.assertIn("religião", aberto["guardrails"]["categorias_liberadas"])
        self.assertLess(aberto["guardrails"]["mensagens_fora_dos_tops"], fechado["guardrails"]["mensagens_fora_dos_tops"])

    def test_html_unico_e_seguro(self):
        r = self._wa("Ana e Bia")
        r["titulo"] = "</script><script>alert(1)</script>"
        h = html(r)
        self.assertNotIn("</script><script>alert(1)", h)
        self.assertNotIn("/*__RETRO__*/null", h)

    def test_cli_instagram_e_contatos(self):
        with tempfile.TemporaryDirectory() as d:
            for args in (["instagram", str(DADOS / "instagram-exemplo.zip")], ["contatos", str(DADOS / "contatos-exemplo.vcf")]):
                out = subprocess.run([sys.executable, "-m", "retrospectiva", *args, "--saida", d, "--json"],
                                     capture_output=True, text=True, cwd=RAIZ)
                self.assertEqual(out.returncode, 0, out.stderr)
                info = json.loads(out.stdout)
                vis = Path(info["json"]).read_text(encoding="utf-8").lower()
                self.assertNotIn("bolsonaro", vis)
                self.assertNotIn("fulano gordo", vis)
                self.assertNotIn("amiga.qualquer", vis)  # conta com 1 só salvamento não aparece


if __name__ == "__main__":
    unittest.main()
