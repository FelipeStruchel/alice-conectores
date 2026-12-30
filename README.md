# alice-conectores

O catálogo da [Alice](https://github.com/FelipeStruchel/alice): as **peças** que ela instala e liga sozinha
(busca por sentido, grafo, navegador, WhatsApp e, depois, a transcrição) e os **conectores** (Google Agenda e
outros), num arquivo só, assinado.

A Alice baixa `catalogo.json` e `catalogo.json.sig` do branch `catalogo` daqui, confere a assinatura Ed25519 com a
chave pública que vem no núcleo e só então usa o que está dentro. Cada entrada aponta para o release do repositório
da peça, com versão e sha256 fixos: quem troca um arquivo no caminho não consegue instalar nada.

## O que tem aqui

| Pasta ou arquivo | O quê |
| --- | --- |
| `pecas/<id>/peca.json` | O manifesto de cada peça (formato em `docs/pecas.md` do repositório da Alice). |
| `pecas/grafo/fonte.json` | O grafo não tem repositório próprio: o manifesto sai daqui, com os hashes dos pacotes da Neo4j calculados por `ferramentas/fixar_grafo.py`. |
| `conectores/<id>/conector.json` | Os conectores, quando forem publicados como pacote (hoje o Google Agenda ainda mora no repositório da Alice). |
| `runtimes.json` | Os runtimes que as peças usam e a Alice não traz no instalador: o Java 21 (Temurin JRE) de cada sistema, com sha256. |
| `catalogo.json`, `catalogo.json.sig` | O catálogo montado e assinado. Gerados pelo CI depois de cada merge e publicados no branch `catalogo`, que só tem esses dois arquivos; não se edita à mão e não ficam na main. |

## Peças

| Peça | De onde vem | O que traz |
| --- | --- | --- |
| `busca` | release do [alice-busca](https://github.com/FelipeStruchel/alice-busca) | Qwen3-Embedding e bge-reranker-v2-m3, na placa de vídeo, no chip da Apple ou no processador |
| `grafo` | `pecas/grafo/fonte.json` | Neo4j Community 5.26 e o Java 21 do catálogo, sem Docker; senha gerada pela Alice e guardada no cofre |
| `navegador` | release do [alice-navegador](https://github.com/FelipeStruchel/alice-navegador) | O gateway MCP; usa o Chrome que já está no computador, ou o Edge |
| `whatsapp` | release `whatsapp-v*` do [alice](https://github.com/FelipeStruchel/alice) (pasta `whatsapp/`) | O worker do WhatsApp com o Baileys, sem navegador; um pacote para todos os sistemas |

Para publicar uma versão nova de uma peça: faça a tag no repositório dela, copie o `peca.json` do release para
`pecas/<id>/peca.json` num PR daqui, e o CI confere o pacote publicado (`ferramentas/conferir_pacotes.py`) e
assina quando o PR entra na main.

## CI

Em todo PR: cada manifesto confere com o validador do próprio núcleo (`alice-catalogo montar`), os hashes do
grafo batem com os pacotes da Neo4j, e o grafo instala e sobe numa máquina limpa no Ubuntu, no Windows e no Mac,
pelo instalador da Alice, a partir de uma cópia deste catálogo assinada com uma chave descartável (confere também
que o banco aceita a senha do cofre e recusa a errada).

Na main, o CI monta e assina o `catalogo.json` com a chave do catálogo, guardada no segredo
`ALICE_CATALOGO_CHAVE_PRIVADA` deste repositório, e publica no branch `catalogo` (`ferramentas/publicar.sh`). A main
é protegida e só recebe PR, então o robô não escreve nela. No fim, o CI baixa o catálogo do endereço público e falha
se não for igual ao que assinou. Para publicar de novo sem mudar nada, rode o trabalho que falhou outra vez.

### A chave do catálogo (uma vez)

```bash
alice-catalogo chave-nova ~/fora-do-repositorio/catalogo.chave
```

A chave privada fica só com você: cole o conteúdo do arquivo no segredo `ALICE_CATALOGO_CHAVE_PRIVADA` (Settings,
Secrets and variables, Actions) e guarde uma cópia num lugar seguro. A chave pública, que o comando mostra, entra
em `alice_pecas.catalogo.CHAVES` no repositório da Alice. Sem ela, a Alice recusa o catálogo e diz por quê.

## Licença

[PolyForm Noncommercial 1.0.0](LICENSE.md). O Neo4j Community Edition é da Neo4j, sob GPLv3, e o Temurin é do
Eclipse Adoptium, sob GPLv2 com Classpath Exception: este catálogo só aponta para os pacotes oficiais deles.
