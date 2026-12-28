"""Confere que cada pacote das peças publicadas por release bate com o hash e o tamanho do ``peca.json``.

    python ferramentas/conferir_pacotes.py

O grafo tem a conferência dele (``fixar_grafo.py --conferir``), porque os pacotes vêm da Neo4j. As outras peças
vêm dos releases dos repositórios delas, e o ``peca.json`` foi escrito pelo CI de lá: aqui só se confere que o
arquivo publicado ainda é o mesmo.
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FORA = {"grafo"}


def baixar(url: str) -> bytes:
    if not url.startswith("https://github.com/"):
        raise SystemExit(f"endereço fora dos releases do GitHub: {url}")
    with urllib.request.urlopen(url, timeout=120) as r:  # noqa: S310 (só https://github.com/, conferido acima)
        return r.read()


def main() -> int:
    erros = 0
    for arq in sorted((RAIZ / "pecas").glob("*/peca.json")):
        if arq.parent.name in FORA:
            continue
        peca = json.loads(arq.read_text(encoding="utf-8"))
        for p in peca["pacotes"]:
            dados = baixar(p["url"])
            sha = hashlib.sha256(dados).hexdigest()
            ok = sha == p["sha256"] and (p.get("tamanho") in (None, len(dados)))
            print(f"{'ok ' if ok else 'ERRO'} {peca['id']} {peca['versao']} {p['plataforma']}: {sha}")
            erros += not ok
        # as listas de dependências travadas (com o hash de cada pacote) também vêm do release
        for q in peca.get("requisitos_python", []):
            sha = hashlib.sha256(baixar(q["url"])).hexdigest()
            ok = sha == q["sha256"]
            print(f"{'ok ' if ok else 'ERRO'} {peca['id']} {peca['versao']} requisitos {q['plataforma']} {q['variante']}")
            erros += not ok
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
