"""Leitores das exportações oficiais (WhatsApp, Instagram, agenda de contatos).

Todos rodam 100% offline e devolvem estruturas simples. Nenhum parser
envia nada para lugar nenhum.
"""

import io
import zipfile
from pathlib import Path


def ler_texto(caminho: Path, preferir: tuple = (".txt",)) -> str:
    """Lê um .txt ou o primeiro arquivo de texto de um .zip."""
    caminho = Path(caminho)
    if caminho.suffix.lower() == ".zip":
        with zipfile.ZipFile(caminho) as z:
            nomes = [n for n in z.namelist() if n.lower().endswith(preferir)]
            if not nomes:
                raise ValueError(f"Nenhum arquivo {preferir} dentro de {caminho.name}")
            # O WhatsApp do iPhone chama o arquivo de _chat.txt
            nomes.sort(key=lambda n: (not n.endswith("_chat.txt"), len(n)))
            dados = z.read(nomes[0])
    else:
        dados = caminho.read_bytes()
    for cod in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            return dados.decode(cod)
        except UnicodeDecodeError:
            continue
    return dados.decode("utf-8", errors="replace")


def abrir_zip_ou_pasta(caminho: Path):
    """Devolve uma lista (nome, bytes) de todos os arquivos de um zip ou pasta."""
    caminho = Path(caminho)
    if caminho.is_dir():
        return [(str(p.relative_to(caminho)), p.read_bytes()) for p in caminho.rglob("*") if p.is_file()]
    if caminho.suffix.lower() == ".zip":
        with zipfile.ZipFile(caminho) as z:
            return [(n, z.read(n)) for n in z.namelist() if not n.endswith("/")]
    return [(caminho.name, caminho.read_bytes())]


__all__ = ["ler_texto", "abrir_zip_ou_pasta", "io"]
