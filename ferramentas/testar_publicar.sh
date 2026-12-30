#!/usr/bin/env bash
# Testa ferramentas/publicar.sh contra um repositório de mentira cuja main recusa push direto, como a de verdade.
set -euo pipefail
raiz="$(cd "$(dirname "$0")/.." && pwd)"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
export GIT_AUTHOR_NAME=teste GIT_AUTHOR_EMAIL=teste@exemplo.invalid
export GIT_COMMITTER_NAME=teste GIT_COMMITTER_EMAIL=teste@exemplo.invalid
falhar() { echo "FALHOU: $1"; exit 1; }

git init -q --bare -b main "$t/origem.git"
git init -q -b main "$t/copia"
cd "$t/copia"
git remote add origin "file://$t/origem.git"
mkdir ferramentas && cp "$raiz/ferramentas/publicar.sh" ferramentas/
git add . && git commit -qm inicio && git push -q origin main
cat >"$t/origem.git/hooks/update" <<'H'
#!/bin/sh
[ "$1" != refs/heads/main ] || { echo "GH006: Protected branch update failed"; exit 1; }
H
chmod +x "$t/origem.git/hooks/update"
git commit -q --allow-empty -m direto
if git push -q origin main 2>/dev/null; then falhar "a main de mentira aceitou push direto"; fi

publicado() { git -C "$t/origem.git" show "catalogo:$1"; }

ferramentas/publicar.sh trazer
if ferramentas/publicar.sh publicar; then falhar "publicou sem catálogo"; fi
echo um >catalogo.json && echo sig-um >catalogo.json.sig
ferramentas/publicar.sh publicar
[ "$(publicado catalogo.json)" = um ] || falhar "o catálogo não chegou"
[ "$(git -C "$t/origem.git" ls-tree --name-only catalogo | tr '\n' ' ')" = "catalogo.json catalogo.json.sig " ] ||
  falhar "o branch tem mais que os dois arquivos"

ferramentas/publicar.sh publicar | grep -q "sem mudança" || falhar "publicou de novo sem mudança"
echo dois >catalogo.json && echo sig-dois >catalogo.json.sig
ferramentas/publicar.sh publicar
[ "$(publicado catalogo.json.sig)" = sig-dois ] || falhar "a versão nova não chegou"
[ "$(git -C "$t/origem.git" rev-list --count catalogo)" = 2 ] || falhar "o histórico do branch se perdeu"

rm catalogo.json catalogo.json.sig
ferramentas/publicar.sh trazer
[ "$(cat catalogo.json)" = dois ] || falhar "não trouxe a cópia publicada"

export TENTATIVAS=1 ESPERA=0 CATALOGO_URL="file://$t/ar/catalogo.json"
if ferramentas/publicar.sh conferir 2>/dev/null; then falhar "deu por no ar um endereço vazio"; fi
mkdir "$t/ar" && cp catalogo.json catalogo.json.sig "$t/ar/"
ferramentas/publicar.sh conferir
echo velha >"$t/ar/catalogo.json.sig"
if ferramentas/publicar.sh conferir; then falhar "aceitou a assinatura velha"; fi
echo "publicar.sh: tudo certo"
