"""Gera docs/muse/muse_retrospectiva.py: UM arquivo, só biblioteca padrão, para rodar dentro do Muse.

    python3 -m muse.empacotar            # grava docs/muse/muse_retrospectiva.py

Embute o código do `muse/`, o léxico de temas sensíveis e o config. Nada é baixado em tempo de execução.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORDEM = [("retrospectiva.guardrails", RAIZ / "retrospectiva/guardrails/__init__.py"),
         ("muse.carregar", RAIZ / "muse/carregar.py"), ("muse.sinais", RAIZ / "muse/sinais.py"),
         ("muse.temas", RAIZ / "muse/temas.py"), ("muse.metricas", RAIZ / "muse/metricas.py"),
         ("muse.slides", RAIZ / "muse/slides.py"), ("muse.render", RAIZ / "muse/render.py"),
         ("muse.cli", RAIZ / "muse/cli.py")]

STUB = '''#!/usr/bin/env python3
"""Retrospectiva dos salvos do Instagram (fluxo Muse). Arquivo único, só biblioteca padrão, roda offline.

GERADO por `python3 -m muse.empacotar` a partir do repositório (versão {hash}).
Uso: python3 muse_retrospectiva.py resumo.json --saida retrospectiva [--cobertura "325 de 335"]
O código-fonte legível está em https://github.com/neosferabr/retrospectiva (pastas muse/ e retrospectiva/guardrails/).
"""
import json, sys, tempfile, types
from pathlib import Path

MODULOS = {modulos}
LEXICOS = {lexicos}
CONFIG = {config}


def _preparar():
    tmp = Path(tempfile.mkdtemp(prefix="muse_"))
    (tmp / "lexicos").mkdir()
    for nome, txt in LEXICOS.items():
        (tmp / "lexicos" / nome).write_text(txt, encoding="utf-8")
    (tmp / "config.json").write_text(json.dumps(CONFIG), encoding="utf-8")
    for pacote in ("retrospectiva", "muse"):
        m = types.ModuleType(pacote); m.__path__ = []; sys.modules[pacote] = m
    for nome, fonte in MODULOS.items():
        m = types.ModuleType(nome)
        m.__package__ = nome.rpartition(".")[0]
        sys.modules[nome] = m
        setattr(sys.modules[m.__package__], nome.rpartition(".")[2], m)
        m.__dict__["__file__"] = str(tmp / (nome + ".py"))
        exec(compile(fonte, nome, "exec"), m.__dict__)
        if nome == "retrospectiva.guardrails":
            m.PASTA = tmp / "lexicos"
    sys.modules["muse.cli"].CONFIG = tmp / "config.json"


if __name__ == "__main__":
    _preparar()
    sys.exit(sys.modules["muse.cli"].main())
'''


def construir() -> str:
    modulos = {nome: caminho.read_text(encoding="utf-8") for nome, caminho in ORDEM}
    lexicos = {p.name: p.read_text(encoding="utf-8") for p in sorted((RAIZ / "retrospectiva/guardrails/lexicos").glob("*.txt"))}
    config = json.loads((RAIZ / "muse/config.json").read_text(encoding="utf-8"))
    h = hashlib.sha256(json.dumps([modulos, lexicos, config], sort_keys=True).encode()).hexdigest()[:10]
    return STUB.format(hash=h, modulos=_lit(modulos), lexicos=_lit(lexicos), config=_lit(config))


def _lit(obj) -> str:
    return "{\n" + "".join(f"    {k!r}: {v!r},\n" for k, v in obj.items()) + "}" if isinstance(obj, dict) and all(isinstance(v, str) for v in obj.values()) else repr(obj)


def main():
    destino = RAIZ / "docs/muse/muse_retrospectiva.py"
    destino.write_text(construir(), encoding="utf-8")
    print(f"{destino} ({destino.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
