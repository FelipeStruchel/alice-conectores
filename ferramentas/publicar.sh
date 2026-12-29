#!/usr/bin/env bash
# Publica catalogo.json e catalogo.json.sig no branch "catalogo", que só tem esses dois arquivos e é de onde a
# Alice lê. A main é protegida (só recebe PR com os testes verdes) e o robô não escreve nela.
#
#   ferramentas/publicar.sh trazer     põe aqui a cópia publicada, se houver: sem mudança, a data não muda
#   ferramentas/publicar.sh publicar   grava a cópia daqui no branch, sem reescrever o histórico dele
#   ferramentas/publicar.sh conferir   espera o endereço público servir exatamente os arquivos daqui
set -euo pipefail

BRANCH=catalogo
URL="${CATALOGO_URL:-https://raw.githubusercontent.com/FelipeStruchel/alice-conectores/$BRANCH/catalogo.json}"
ARQUIVOS=(catalogo.json catalogo.json.sig)
cd "$(git rev-parse --show-toplevel)"

ja_existe() {
  local codigo=0
  git ls-remote --exit-code --heads origin "refs/heads/$BRANCH" >/dev/null || codigo=$?
  case $codigo in
    0) git fetch --quiet --depth 1 origin "refs/heads/$BRANCH" ;;
    2) return 1 ;; # o servidor respondeu, e o branch ainda não existe
    *) echo "não consegui ler o repositório"; exit 1 ;;
  esac
}

case "${1:-}" in
  trazer)
    if ja_existe; then
      for a in "${ARQUIVOS[@]}"; do git show "FETCH_HEAD:$a" >"$a"; done
      echo "catálogo publicado trazido"
    else
      echo "ainda não há catálogo publicado"
    fi
    ;;
  publicar)
    for a in "${ARQUIVOS[@]}"; do [ -s "$a" ] || { echo "falta $a: monte e assine antes"; exit 1; }; done
    pai=()
    if ja_existe; then pai=(-p "$(git rev-parse FETCH_HEAD)"); fi
    arvore=$(for a in "${ARQUIVOS[@]}"; do printf '100644 blob %s\t%s\n' "$(git hash-object -w "$a")" "$a"; done | git mktree)
    if [ ${#pai[@]} -gt 0 ] && [ "$arvore" = "$(git rev-parse 'FETCH_HEAD^{tree}')" ]; then
      echo "catálogo sem mudança"
      exit 0
    fi
    novo=$(git commit-tree "$arvore" "${pai[@]}" -m "chore(catalogo): montar e assinar ($(git rev-parse --short HEAD))")
    git push origin "$novo:refs/heads/$BRANCH"
    ;;
  conferir)
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    for _ in $(seq "${TENTATIVAS:-40}"); do # o GitHub guarda cada arquivo por uns 5 minutos
      if curl -fsSL -o "$tmp/catalogo.json" "$URL" && curl -fsSL -o "$tmp/catalogo.json.sig" "$URL.sig" &&
        cmp -s catalogo.json "$tmp/catalogo.json" && cmp -s catalogo.json.sig "$tmp/catalogo.json.sig"; then
        echo "no ar: $URL"
        exit 0
      fi
      sleep "${ESPERA:-15}"
    done
    echo "::error::$URL não serve o catálogo que acabou de ser assinado"
    exit 1
    ;;
  *) echo "uso: $0 trazer|publicar|conferir"; exit 2 ;;
esac
