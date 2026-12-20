"""Escreve ``pecas/grafo/peca.json`` a partir de ``pecas/grafo/fonte.json``: baixa os pacotes do Neo4j
Community da versão fixada (o de Linux e Mac, e o de Windows), calcula o sha256 e o tamanho de cada um e põe no
manifesto. Roda no CI (o workflow "Fixar"), que confere que o manifesto do repositório bate com o calculado.

    python ferramentas/fixar_grafo.py            # escreve
    python ferramentas/fixar_grafo.py --conferir # só confere (falha se mudou)
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIST = "https://dist.neo4j.org"
PLATAFORMAS_UNIX = ("linux-x64", "linux-arm64", "darwin-x64", "darwin-arm64")


def baixar(url: str) -> tuple[str, int]:
    h, n = hashlib.sha256(), 0
    with urllib.request.urlopen(url, timeout=300) as r:  # noqa: S310 (https fixo da Neo4j)
        for pedaco in iter(lambda: r.read(1 << 20), b""):
            h.update(pedaco)
            n += len(pedaco)
    return h.hexdigest(), n


def montar() -> dict:
    fonte = json.loads((RAIZ / "pecas" / "grafo" / "fonte.json").read_text(encoding="utf-8"))
    versao = fonte.pop("neo4j")
    raiz = f"neo4j-community-{versao}"
    unix, win = f"{DIST}/{raiz}-unix.tar.gz", f"{DIST}/{raiz}-windows.zip"
    sha_unix, tam_unix = baixar(unix)
    sha_win, tam_win = baixar(win)
    pacotes = [
        {"plataforma": p, "url": unix, "sha256": sha_unix, "tamanho": tam_unix, "raiz": raiz}
        for p in PLATAFORMAS_UNIX
    ]
    pacotes.append({"plataforma": "win-x64", "url": win, "sha256": sha_win, "tamanho": tam_win, "raiz": raiz})
    ordem = ["id", "titulo", "versao", "contrato", "fonte", "descricao"]
    peca = {k: fonte[k] for k in ordem} | {"pacotes": pacotes} | {k: v for k, v in fonte.items() if k not in ordem}
    return peca


def main() -> int:
    alvo = RAIZ / "pecas" / "grafo" / "peca.json"
    texto = json.dumps(montar(), ensure_ascii=False, indent=2) + "\n"
    if "--conferir" in sys.argv:
        if not alvo.exists() or alvo.read_text(encoding="utf-8") != texto:
            print(texto)
            print("pecas/grafo/peca.json não bate com o calculado (acima)", file=sys.stderr)
            return 1
        print("pecas/grafo/peca.json confere")
        return 0
    alvo.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
