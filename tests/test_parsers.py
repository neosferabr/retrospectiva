import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from retrospectiva.parsers import contatos, instagram, whatsapp

ANDROID = """01/01/2026 00:00 - As mensagens e as chamadas são protegidas com a criptografia de ponta a ponta.
25/12/2026 14:32 - Ana: bom dia!
25/12/2026 14:33 - Bia Lima: <Mídia oculta>
25/12/2026 14:34 - Ana: primeira linha
continua aqui
25/12/2026 14:35 - Bia Lima: Mensagem apagada
25/12/2026 14:36 - Ana adicionou Caio
25/12/2026, 14:37 - Caio: oi <Mensagem editada>
"""

IOS = """[01/01/26, 00:00:01] Grupo: ‎As mensagens e as chamadas são protegidas com a criptografia de ponta a ponta.
‎[13/03/2026, 08:12:44] Ana: ‎áudio ocultado
[13/03/2026, 08:13:01] ~ Bia: tô indo
[13/03/2026, 08:14:01] Grupo: ‎Ana adicionou Caio
"""

INGLES = """12/25/25, 2:32 PM - Ana: good morning
12/25/25, 11:05 PM - Bia: image omitted
"""


class TestWhatsApp(unittest.TestCase):
    def test_android(self):
        m = whatsapp.parse(ANDROID)
        self.assertEqual([x.autor for x in m], ["Ana", "Bia Lima", "Ana", "Bia Lima", "Caio"])
        self.assertEqual(m[1].tipo, "midia")
        self.assertEqual(m[2].texto, "primeira linha\ncontinua aqui")
        self.assertEqual(m[3].tipo, "apagada")
        self.assertEqual(m[4].texto, "oi")
        self.assertEqual(m[0].quando.month, 12)

    def test_iphone(self):
        m = whatsapp.parse(IOS)
        self.assertEqual(len(m), 2)
        self.assertEqual(m[0].tipo, "audio")
        self.assertEqual(m[1].autor, "Bia")
        self.assertEqual((m[1].quando.day, m[1].quando.month), (13, 3))

    def test_ingles_ampm(self):
        m = whatsapp.parse(INGLES)
        self.assertEqual(m[0].quando.hour, 14)
        self.assertEqual(m[1].quando.hour, 23)
        self.assertEqual(m[1].tipo, "midia")
        self.assertEqual((m[0].quando.month, m[0].quando.day), (12, 25))

    def test_zip_e_nome(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "Conversa do WhatsApp com Os Brabos.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("_chat.txt", IOS)
            self.assertEqual(len(whatsapp.ler(p)), 2)
            self.assertEqual(whatsapp.nome_do_arquivo(p), "Os Brabos")


class TestInstagram(unittest.TestCase):
    def test_formatos(self):
        salvos = {"saved_saved_media": [{"title": "receitas", "string_map_data": {"Saved on": {"href": "x", "timestamp": 1767268800}}}]}
        curtidos = {"likes_media_likes": [{"title": "cafÃ©zinho", "string_list_data": [{"timestamp": 1767268800}]}]}
        col = {"saved_saved_collections": [{"title": "Collection", "string_map_data": {"Name": {"value": "Receitas"}}},
                                           {"title": "receitas", "string_map_data": {"Added Time": {"timestamp": 1767268800}}}]}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ig.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("a/saved_posts.json", json.dumps(salvos))
                z.writestr("a/liked_posts.json", json.dumps(curtidos))
                z.writestr("a/saved_collections.json", json.dumps(col))
            exp = instagram.ler(p)
        tipos = sorted(i.tipo for i in exp.itens)
        self.assertEqual(tipos, ["colecao", "curtido", "salvo"])
        self.assertIn("cafézinho", [i.conta for i in exp.itens])  # conserta o mojibake
        self.assertEqual(exp.colecoes, {"Receitas": 1})


class TestContatos(unittest.TestCase):
    def test_vcf(self):
        vcf = ("BEGIN:VCARD\nVERSION:2.1\nFN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:Jo=C3=A3o Pedreiro\n"
               "TEL;CELL:+55 11 98888-7777\nBDAY:1990-03-12\nNOTE:segredo\nEND:VCARD\n"
               "BEGIN:VCARD\nFN:Tia Lúcia\nTEL:21999998888\nEND:VCARD\n")
        c = contatos.parse_vcf(vcf)
        self.assertEqual(c[0].nome, "João Pedreiro")
        self.assertEqual(c[0].aniversario.month, 3)
        self.assertFalse(hasattr(c[0], "nota"))
        self.assertEqual(len(c), 2)

    def test_csv_google(self):
        csv = "Name,Given Name,Phone 1 - Value,Birthday\nAna Souza,Ana,+55 31 99999-1111,1991-07-04\n"
        c = contatos.parse_csv(csv)
        self.assertEqual(c[0].nome, "Ana Souza")
        self.assertEqual(c[0].telefones, ["+55 31 99999-1111"])


if __name__ == "__main__":
    unittest.main()
