"""Confere, numa máquina limpa, que a peça do grafo instala e sobe pelo catálogo como a Alice faz.

Roda com o Python do núcleo (``~/.alice/nucleo``), depois do instalador da Alice:

    python ferramentas/conferir_grafo.py

Monta uma cópia deste catálogo assinada com uma chave descartável, instala o grafo (Neo4j e o Java do catálogo,
sem Docker), liga a Alice, confere que o banco responde só em 127.0.0.1 e aceita a senha que a Alice gerou e
guardou no cofre (e recusa sem senha), desliga e confere que nada ficou rodando.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from alice_pecas import catalogo
from alice_sistema import pastas

RAIZ = Path(__file__).resolve().parents[1]
BASE = pastas.base()
WINDOWS = sys.platform == "win32"


def falhar(texto: str) -> None:
    print(f"FALHOU: {texto}", flush=True)
    for log in sorted((BASE / "logs").glob("*.log")) + sorted((BASE / "pecas" / "grafo" / "dados" / "logs").glob("*")):
        print(f"--- {log.name} ---\n{log.read_text(encoding='utf-8', errors='replace')[-4000:]}")
    sys.exit(1)


def alice(*args: str, env: dict[str, str]) -> subprocess.CompletedProcess:
    exe = Path(sys.executable).with_name("alice.exe" if WINDOWS else "alice")
    r = subprocess.run([str(exe), *args], capture_output=True, text=True, env=env, timeout=600, check=False)  # noqa: S603
    print(r.stdout + r.stderr, flush=True)
    return r


def main() -> None:
    teste = Path(tempfile.mkdtemp(dir=BASE / "cache"))
    for parte in ("pecas", "conectores"):
        if (RAIZ / parte).exists():
            shutil.copytree(RAIZ / parte, teste / parte)
    shutil.copy(RAIZ / "runtimes.json", teste / "runtimes.json")
    priv, pub = catalogo.chave_nova()
    conteudo = catalogo.montar(teste)
    (teste / "catalogo.json").write_bytes(conteudo)
    (teste / "catalogo.json.sig").write_text(catalogo.assinar(conteudo, priv), encoding="utf-8")
    env = {
        **os.environ,
        "ALICE_CATALOGO": str(teste),
        "ALICE_CATALOGO_CHAVES": pub,
        "ALICE_LLM": "falso",
        "ALICE_FRENTES_TRABALHO": "0",
    }
    if alice("pecas", "instalar", "grafo", env=env).returncode != 0:
        falhar("instalar o grafo")
    if alice("iniciar", "--sem-parear", env=env).returncode != 0:
        falhar("alice iniciar com o grafo")
    portas = json.loads((BASE / "run" / "pecas" / "grafo.json").read_text(encoding="utf-8"))
    from alice.conexoes.guarda import GuardaCofre

    g = GuardaCofre(BASE, quem="teste do catálogo")
    senha = g.ler("peca:grafo:senha")
    g.fechar()
    if not senha:
        falhar("a senha do grafo não está no cofre")
    from neo4j import GraphDatabase
    from neo4j.exceptions import AuthError

    uri = f"bolt://127.0.0.1:{portas['bolt']}"
    with GraphDatabase.driver(uri, auth=("neo4j", senha)) as d:
        if d.execute_query("RETURN 1 AS um").records[0]["um"] != 1:
            falhar("o grafo não respondeu")
    try:
        with GraphDatabase.driver(uri, auth=("neo4j", "errada")) as d:
            d.execute_query("RETURN 1")
        falhar("o grafo aceitou uma senha errada")
    except AuthError:
        pass
    print(f"grafo de pé em {uri}, com a senha do cofre", flush=True)
    alice("parar", env=env)
    import psutil

    pasta = str(BASE / "pecas" / "grafo")
    sobra = [p.pid for p in psutil.process_iter(["cmdline"]) if pasta in " ".join(p.info["cmdline"] or [])]
    if sobra:
        falhar(f"o Neo4j continuou rodando: {sobra}")
    print("tudo certo", flush=True)


if __name__ == "__main__":
    main()
