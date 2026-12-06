# Percival KG — notas de release candidata (não publicada)

**Rascunho para revisão do operador — sem sign-off, tag ou publicação.**
Percival é independente, derivado do nanobot. A versão de lançamento é
0.2.0; o escopo inicial de imagem é `linux/amd64` com runtime Debian stable
slim. O conjunto final de artefatos/canais (incluindo eventual pacote Python ou
TUI standalone) e seus destinos ainda requer definição e gates próprios. Ver
[governança](percival-governance.md).

- Metadados locais neste checkout: `percival-ai` 0.2.0, a versão de lançamento do Percival. Isso não é uma release publicada e não cria tag. `nanobot-ai` 0.3.5 é a distribuição herdada, histórica. Sem versão/tag KG aprovada.
- Native: 20 CM + 14 AK, 12 skills descobertas, CLI `nanobot kg`, gateway
  autenticado + SPA React/D3 em `/kg-interface/`.
- SHA candidato final: **a definir** após gates e revisão do operador; o
  commit F9 histórico não é automaticamente o candidato à versão 0.2.0.
  Verificar novamente o snapshot SPA e a exclusão dos assets obsoletos
  no SHA exato escolhido.
- Migração: seguir [guia](kg-migration.md); manter os MCPs instaláveis para
  rollback, backup **incluindo** `sources/` e `assets/` e ensaio em cópia.
- Incompatibilidades: `cmEnrichModel`/`cmEnrichBaseUrl` rejeitados; enrich e
  imagem usam provider do turno. Grafo nativo não gera HTML/rotulagem graphify.
  Para áudio AK, a decisão B5 usa o serviço Groq Whisper do nanobot: envia o
  arquivo à Groq, requer credencial/configuração explícita e não troca o
  modelo de chat do turno. A integração foi testada com HTTP simulado; falta
  prova com credencial e arquivo reais.
- Distribuição/plataformas: primeira versão de imagens do Percival planejada
  para `linux/amd64` com base de runtime Debian stable slim (decisão de Bill,
  2026-10-30; Stage-2 §8.3 item 21). Isso não qualifica todas as distribuições
  Linux, Windows ou macOS como hosts. O backend `msvcrt` continua no vendor do
  core para desenvolvedores Windows; CI KG executa em `ubuntu-latest`. ARM64,
  outros hosts e a base Debian decidida ainda dependem de implementação e
  validação próprias antes de qualquer anúncio de suporte.

## Proveniência verificada em clone limpo do fork (A3)

Em clone sem vizinhos a partir do commit `3129e0f1` (sem `webui/` ou
`spa/` vizinhos), em `uv build --sdist` → `uv build --wheel` → instalação
isolada em Python 3.12:

- `nanobot/web/kg-interface/SOURCE.json` aponta para a revisão
  `f607d6a2f97d7a539170e99ec843c3cd02691b47` com `dirty=false`.
- Os 9 assets KG (LICENSE, index.html, JS, JS map, CSS, dois PNG, ASSETS-SPEC,
  SVG) batem SHA-256 com `SOURCE.json`.
- Nenhum dos 3 assets obsoletos (`index-DoY8kHsm.css`, `index-ZIxPmxp_.js`
  e `.js.map`) está presente na árvore ou no tarball.
- As 12 skills KG (6 AK + 6 CM) são descobertas por `SkillsLoader` no venv
  instalado.
- `nanobot kg graph rebuild --help`, `nanobot kg doctor --help` e
  `nanobot kg bundle --help` funcionam a partir do wheel instalado.
- Testes `tests/kg` no clone limpo: 121 passed / 2 skipped (sem o teste de
  browser).
- Smoke scripts (`scripts/kg_platform_lock_smoke.py` e
  `scripts/kg_platform_modality_smoke.py`) passaram no Linux naquele clone;
  a CI do commit candidato ainda precisa ser verificada. macOS/Windows
  não são plataformas suportadas do Percival.

## Known limitations e gates abertos

- B6/B7: ensaio de migração/rollback com bundles reais e decisão de cutover
  `kg.mode="native"` são do operador; testes sintéticos não substituem isso.
- Áudio Groq: HTTP simulado testado; falta amostra consentida e credencial
  real para medir custo, latência e resultado.
- A leitura de 2026-10-25 em B12 não achou jobs Windows ou macOS em
  `ci.yml`, `kg-platform.yml` e `tui-release.yml`. Isso inspeciona a fonte
  e não substitui a CI do SHA candidato. O empacotamento TUI herdado ainda
  descreve cinco plataformas; o alvo aplicável desta revisão é `linux-x64`.
- UI e memória customizadas e suporte MCP-in-Docker ainda têm trabalho
  planejado; não anunciá-los como funcionalidades lançadas.
- SHA candidato final, conjunto de artefatos/destinos e sign-off final ainda
  indefinidos; o alvo de imagem linux/amd64 não é autorização de publicação.

Gate de publicação: seguir [checklist Percival](releasing.md).
O plano F9 saiu deste checkout em 2026-10-29. Continuam obrigatórios o
smoke de wheel/sdist isolado, o ensaio em **cópias de bundles reais**,
validação operacional do áudio e CI Linux no SHA candidato. O agente redige
changelog, limitações e referências; o operador assina a versão final antes
de tag, repositório público ou publicação.

## Repos legados congelados (2026-10-06)

`percival-collective-memory` e `percival-acquire-knowledge` foram congelados
(D5/D10) com tag `legacy-final` apontando para o último commit antes do
banner EOL. O relatório F0 de 2026-10-05 saiu deste checkout em 2026-10-29.
O `MIGRATION.md` na raiz de cada repositório legado guarda o mapeamento de
tools, migração de `config.json` e rollback via tag `legacy-final`. A flag
`Archive this repository` será aplicada pelo operador no console web do
GitHub (CM primeiro, AK em seguida); não depende de `gh auth login`.
Evitar novas instalações dos MCPs legados. O metadado local `percival-ai` 0.2.0
não é uma release publicada. `nanobot-ai` 0.3.5 é a distribuição herdada; não
instalar esse pacote da HKUDS como Percival, e não recomendar upgrade público.
