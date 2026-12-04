"""Diagnóstico: recusa arquivos ruins antes de ler e só devolve agregados."""

import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from retrospectiva import diagnostico as dg

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "exemplos" / "dados"


def setUpModule():
    from tests.test_ponta_a_ponta import setUpModule as gerar
    gerar()


class TestDiagnostico(unittest.TestCase):
    def test_agregados_sem_conteudo(self):
        d = dg.diagnosticar_whatsapp(DADOS / "Conversa do WhatsApp com Família Souza.txt")
        self.assertTrue(d["viavel"])
        self.assertEqual(d["contexto"]["mood_sugerido"], "familia")
        self.assertGreater(d["temas_sensiveis"]["semanas_delicadas"], 0)
        texto = json.dumps(d, ensure_ascii=False).lower()
        for proibido in ("porra", "faleceu", "bolsonaro", "souza", "deus", "velório"):
            self.assertNotIn(proibido, texto)

    def test_recusa_texto_gigante(self):
        with mock.patch.object(dg, "LIMITE_TEXTO", 1000):
            with self.assertRaises(dg.ArquivoRecusado):
                dg.inspecionar_arquivo(DADOS / "Conversa do WhatsApp com Os Brabos.txt")

    def test_zip_com_midia_avisa_e_sem_txt_recusa(self):
        chat = (DADOS / "Conversa do WhatsApp com Ana e Bia.txt").read_bytes()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "com-midia.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("_chat.txt", chat)
                z.writestr("00000001-PHOTO.jpg", b"\0" * (21 * 1024 * 1024))
            info = dg.inspecionar_arquivo(p)
            self.assertEqual(info["midias_no_zip"], {"foto": 1})
            self.assertTrue(any("Sem mídia" in a for a in info["avisos"]))
            vazio = Path(d) / "sem-txt.zip"
            with zipfile.ZipFile(vazio, "w") as z:
                z.writestr("foto.jpg", b"x")
            with self.assertRaises(dg.ArquivoRecusado):
                dg.inspecionar_arquivo(vazio)

    def test_zip_bomba(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bomba.zip"
            with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("_chat.txt", b"a" * (30 * 1024 * 1024))
            with self.assertRaises(dg.ArquivoRecusado):
                dg.inspecionar_arquivo(p)


if __name__ == "__main__":
    unittest.main()
