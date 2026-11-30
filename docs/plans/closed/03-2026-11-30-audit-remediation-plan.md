# Plano de remediação — achados da auditoria de issues e planos (2026-11-30)

**Data / revisão:** 2026-11-30 / 1.3 — concluído.
**Posição na sequência de execução:** **03 de 03** — execução técnica concluída.
Depende do estado registrado no passo 01 (tracker) e das decisões D-1…D-8 do
passo 02 (guia do owner, concluído e arquivado).
**ID / estado:** S2-NB-AR — concluído em 2026-11-30. W-23, W-24 e W-27 têm
resultado registrado. W-11 e W-12 permanecem adiados. O overlay de deploy da
IaC não está aplicado a nenhum host. A issue da WebUI foi fechada por
decisão de Bill Kopp e está em `docs/issues/closed/`.
**Checkout:** `/home/bill/Projects/nanobot`, `main` local após `a7de553f`.
O `.obsidian/workspace.json` local fica de fora.
**Responsável:** Bill Kopp é o único owner, trabalhador, decisor e signatário do
Percival, das aplicações MCP relacionadas e da infraestrutura IaC da Positronic
Bean Labs; executor técnico: Positronic.
**Contato:** `bill.kopp.dev@gmail.com`; site `labs.positronicbean.com` (em
desenvolvimento).

**Origem:** [auditoria de 2026-11-30](../../audits/2026-11-30-issues-and-plans-audit.md).
A evidência medida está no [tracker §8.14](01-2026-10-27-stage-2-remediation-plan.md).
As decisões estão em §8.3, itens 27–34. O texto da §3 abaixo é o achado original;
o quadro de fases é o estado atual.

**Natureza.** Este plano não substitui o tracker. Cada item aponta para a ação
de origem ou para a issue. Nada aqui autoriza publicação, deploy, mutação de
runtime ou promoção de release.

## 1. Quadro de execução

- [x] **Fase 0 — Registro e decisões.** W-25, W-26 e W-28 corrigiram o tracker
  e o guia. D-1…D-8 estão em §8.3. O guia do owner está em `docs/plans/closed/`.
- [x] **Fase 1 — Código local no Percival.** W-01…W-10, W-14…W-22 estão
  implementados neste checkout. A medição de W-05 está no tracker §8.14.
  O gate remoto desses itens segue adiado com D-8; ele não segura a fase.
- [x] **Fase 2 — Fora desta campanha.** W-11 (D-8) e W-12 (D-4) ficam para uma
  versão mais madura do agente. W-13 está cumprido: os commits citados estão
  em `origin/main`.
- [x] **Fase 3 — O que ainda é trabalho.** W-23, W-24 e W-27 estão feitos.
  O overlay da IaC não foi aplicado ao host.

### 1.1 Onde cada coisa mora

| Documento | Papel | Não contém |
|---|---|---|
| **01** — [tracker Stage-2](01-2026-10-27-stage-2-remediation-plan.md) | Registro mestre: decisões, evidência, estado por ação. | Lista de tarefas executáveis. |
| **02** — [guia do owner](02-2026-10-29-stage-2-owner-actions-guide.md) | Concluído em 2026-11-30. | Itens de código. |
| **03** — Este plano | Execução técnica da auditoria. | Segundo registro de decisão. |
| — — [Issue da WebUI](../../issues/closed/2026-11-01-mcp-docker-ui-status-load-error.md) | Fechada em 2026-11-30 por decisão de Bill Kopp. | Plano de correção (Lote 1). |

Um item aparece em um documento como tarefa. A decisão vive uma vez em §8.3.

### 1.2 Onde cada item é executado

| Repositório | Itens | Observação |
|---|---|---|
| Percival (este checkout) | W-01…W-10, W-12…W-23, W-25, W-26, W-28 | Código, testes, CI, docs e compose do produto. |
| `pblabs-mcp-index` | W-24 | Manifesto do AgentMail. |
| IaC | W-27 | Compose de deploy futuro e contrato compartilhado. |
| Conta do owner | W-11 | Adiado por D-8. |

## 2. Restrições

- A forma persistida de `tools.mcpDocker` (schema 1) não muda.
- Metadata de catálogo nunca concede confiança ou privilégio de runtime.
- Labels `owner` / `managed-by` / `server-id` / identidade de instância ausentes
  ou divergentes são recusadas antes de qualquer mutação.
- Estado guardado não é apresentado como atual quando a leitura falhou.
- Não executar `ruff format`.
- Bill é o único decisor. Uma decisão registrada cobre os artefatos listados.
- Reutilizar evidência cujo pressuposto não mudou (`.agent/workflow.md`).
- Nenhum teste novo sem caminho alcançável e contrato real.

## 3. Diagnóstico original

Os itens nasceram de cinco causas. O código citado aqui é o da auditoria.
O quadro da §1 e as caixas de cada item dizem o que já mudou.

**C1 — Contenção entre chamada longa e observação.** A observação adquiria
`server.lock` sem timeout e só consultava o cache depois; a WebUI abortava em
20 s. Itens W-01…W-05. **Estado:** implementado; números de W-05 no tracker.

**C2 — Identidade de sessão no broker.** Dois `initialize` concorrentes
colidiam na chave `("", 0)` e a resposta HTTP 409 derrubava o servidor no SDK.
Itens W-06…W-08. **Estado:** `initialize` saiu da deduplicação; a colisão
residual é HTTP 200 com JSON-RPC `-32000` (D-3).

**C3 — Gate remoto.** Seis dos dez runs agendados anteriores falharam no job
`MCP Docker broker smoke (Engine 27.5.1)`. O último run continua
`43009954018` (2026-11-11, SHA `2e7d7f74`). O caminho de CI da época passava
`PERCIVAL_DISPOSABLE_ENGINE29` e o filtro de paths não cobria o harness de
A-002. A CI gera SBOM e não tem Trivy. Itens W-09…W-13. **Estado:** W-09 e
W-10 estão no código; W-11 e W-12 estão adiados; W-13 foi enviado. A frase
“quatro commits locais nunca foram enviados” descreve o achado, não o `main`
atual.

**C4 — Cobertura de aceite.** A-011 não tinha consumidor no Percival; A-012
não tinha ensaio versionado; `tools/list` não paginava; falha de transporte
podia parecer capacidade ausente. Itens W-14, W-15, W-22, W-23, W-24.
**Estado:** W-14, W-15, W-22 e W-23 estão no código, com o ensaio A-012
passando em DinD descartável. W-24 declara `server.json` no índice.

**C5 — Registro e contrato.** Afirmações do tracker não reproduziam; o teto de
memória não estava no compose de deploy da IaC; `log_content` tinha default
`True`. Itens W-16…W-21 e W-25…W-28. **Estado:** o default é `False`
(`nanobot/session/manager.py`). W-16…W-20, W-25, W-26 e W-28 estão feitos.
W-27 tem o overlay `compose/percival.deploy.yml` na IaC, sem aplicação.

## 4. Itens

### Lote 1 — WebUI

- [x] **W-01 — Observação dentro do orçamento do cliente.** Cache antes do
  lock; espera de lock limitada; snapshot obsoleto marcado; lista concorrente
  sob orçamento total. Evidência: tracker §8.14 (`broker.py`, `service.py`).
- [x] **W-02 — Falha precisa na página.** Cinco classes (401, timeout, 5xx,
  transporte, resposta inválida); o snapshot anterior permanece visível e
  marcado. Evidência: `webui/src/lib/api.ts`, `McpContainersPage.tsx`.
- [x] **W-03 — A rota isola a falha do manager.** `BrokerUnavailableError` → 503;
  rejeição → 502; corpo `{error:{reason,message}}`. Evidência:
  `nanobot/webui/settings_routes.py`.
- [x] **W-04 — Regressão de contenção.** Cinco testes em
  `tests/mcp_docker/test_broker_observation.py`.
- [x] **W-05 — Latência e discoveries.** Cache 10 s, lock por servidor 10 s,
  lista 15 s com até 8 workers, browser 20 s, 4 `docker attach` num snapshot
  sem cache com resources e prompts. Registro: tracker §8.14. A issue da WebUI
  continua aberta pelos critérios de resolução da própria issue.

### Lote 2 — Sessão

- [x] **W-06 — `initialize` fora da deduplicação.** A deduplicação permanece
  para `tools/call`, `resources/read` e `prompts/*`. Evidência: `broker.py`.
- [x] **W-07 — Colisão residual não derruba o transporte.** D-3: HTTP 200 com
  JSON-RPC `-32000`. Teste `test_a_duplicate_request_is_refused_as_a_jsonrpc_error`.
- [x] **W-08 — `Mcp-Session-Id` da sessão que o broker atribuiu**, antes da
  admissão, estável por conexão. Evidência: tracker §8.14.

### Lote 3 — Gate remoto

- [x] **W-09 — O CI não relaxa o Engine.** `scripts/percival-f2-docker-smoke.sh`
  não exporta `PERCIVAL_DISPOSABLE_ENGINE29`. O script e o job `mcp-broker`
  recusam a variável. Engine 29 fica em `docker-compose.engine29-override.yml`.
- [x] **W-10 — Filtro de paths.** `scripts/percival-i2-runtime-smoke.py` está no
  braço que marca `docker_required` e `mcp_broker_required`
  (`.github/workflows/ci.yml`). `tests/test_ci_path_filters.py` trava a ordem.
- [x] **W-11 — Agenda de CI. Adiado por D-8.** Sem investigação de cota,
  faturamento ou `workflow_dispatch` nesta campanha. Último run:
  `43009954018`.
- [x] **W-12 — Trivy. Adiado por D-4.** Não há lista de exceções. A CI continua
  só com SBOM. Severidade e exceções ficam para um agente mais maduro.
- [x] **W-13 — Push dos commits do achado.** `558370f4`, `9d48c9c8`, `73cfe894`
  e `25fc908b` estão em `origin/main`. O `main` atual é `f6cfe3ad`. D-5 pedia
  o envio ao fim da sequência; o envio ocorreu no encerramento do plano 02.
  Esse push não cria um run de Actions (D-8).

### Lote 4 — Código

- [x] **W-14 — `tools/list` paginado** por `nextCursor`; cursor repetido é
  rejeitado (`broker.py`).
- [x] **W-15 — Falha de transporte não vira capacidade ausente.**
  `_discover_collection` propaga `BrokerError`.
- [x] **W-16 — `TimeoutExpired` no attach** marca `transport_uncertain`.
- [x] **W-17 — `recover` recusa por ownership antes de gravar o store.**
- [x] **W-18 — `_start_stopped` revalida `instance-id`.**
- [x] **W-19 — Policy de aquisição em 0444.** Runbook e contrato documentam
  `install -m 0444`. O teste recusa `0600` e aceita `0444`.
- [x] **W-20 — `generatedAt` em UTC** no inventário
  (`test_inventory_records_generated_at_in_utc`).
- [x] **W-21 — `log_content` default `False`.** D-2. O teste parametriza
  `transient`, `durable` e `opt-in`.

### Lote 5 — Aceite que faltava

- [x] **W-22 — Consumidor da fixture `a011`.**
  `tests/mcp_docker/test_a011_consumer.py` executa
  `tests/mcp_docker/fixtures/a011/consumer.py` contra o preflight da IaC e um
  duplo de Docker: segundo writer recusado, segunda identidade recusada,
  comando recusado não executado.
- [x] **W-23 — Ensaio versionado de A-012.** O comando é
  `scripts/percival-a012-shutdown-rehearsal.py`. Ele sobe só um DinD
  `27.5.1` nomeado, carrega as imagens dadas e não usa o runtime em execução.
  `Dockerfile.mcp-broker` copia `resource_policy.py`. O ensaio passa a parar
  o broker só depois que o fixture grava o marcador no scratch, com a tool
  em espera de 12 s (`A012_CALL_SECONDS`). Em 2026-11-30, com
  `percival-gateway:a012-w23` e `percival-mcp-broker:a012-w23`, o ensaio
  fechou: chamada em voo, SIGTERM com drain e exit 0, restart da mesma
  instância (`RestartCount` 0) e remoção pelo manager. A evidência local
  ficou em `/tmp/percival-a012-parent/a012-adead16z/results.json` e não é
  versionada. Isso não homologa o runtime em execução.
- [x] **W-24 — `*_FILE` do AgentMail.** `servers/agentmail/server.json` declara
  `AGENTMAIL_API_KEY_FILE` e `AGENTMAIL_INBOX_ID_FILE` como filepath
  obrigatório, sem valor e sem digest. O manifest continua
  `manifest-approved`. O catálogo continua vazio. Os testes do índice
  passaram (`python -m unittest tests.test_catalog`, 11 testes). Isso não
  aprova release nem pull. O `main` do índice não foi enviado.

### Lote 6 — Registro

- [x] **W-25 — Afirmações do tracker que não reproduziam.** Corrigidas em
  2026-11-30 com o valor verificável, sem apagar a evidência histórica.
- [x] **W-26 — Guia do owner.** Afirmações defasadas corrigidas; o guia foi
  concluído e movido para `docs/plans/closed/`.
- [x] **W-27 — Teto de D-6 na IaC.** `compose/percival.deploy.yml` no
  repositório da IaC fixa o limite normal em 2048 MiB e o pico, memória
  mais swap, em 2560 MiB, e passa `PERCIVAL_MCP_MEMORY_LIMIT_MB` em 1024.
  O arquivo não tem imagem própria e não foi aplicado. O compose do
  Percival em execução permanece gateway 2048/500 MiB, broker 512/128 MiB
  e MCP 1024 MiB. D-1 continua recusando recriar a frota.
  `check_memory_contract.py` confirma que as cópias concordam nesses
  valores. O teste da IaC exige 2048, 2560 e a variável no YAML.
- [x] **W-28 — Referência cruzada.** §8.13 do tracker aponta para este plano.

## 5. Ordem

A Fase 3 não depende de W-11 nem de W-12.

- W-23 é local ao Percival e pede DinD descartável. Não mexe na frota em execução.
- W-24 é o repositório do índice. O Percival não copia o manifesto.
- W-27 é a IaC. O overlay está escrito e a aplicação no host continua uma
  ação de deploy separada.

## 6. Decisões

O registro único é o tracker §8.3. Nenhuma decisão permanece aberta.

| ID | Efeito neste plano |
|---|---|
| D-1 | Não recriar os 11 containers com `HostConfig.Memory = 0`. |
| D-2 | Fecha W-21. |
| D-3 | Fecha W-07. |
| D-4 | Adia W-12. CI só com SBOM. |
| D-5 | O push dos commits do achado já está em `origin/main`. |
| D-6 | W-27 usa 2048 / 2560 MiB no compose de deploy futuro. |
| D-7 | Status do AgentMail promovido. Resta `server.json` (W-24). |
| D-8 | Adia W-11 e a verificação remota. Sem `workflow_dispatch`. |

## 7. Fora de escopo

- Publicação de imagem, release, tag ou pacote.
- Deploy, cutover, piloto e V-PILOT.
- Recriar a frota MCP (D-1).
- Trivy, exceções e a parada do Actions (D-4, D-8).
- Restaurar trackers legados.
- Tratar SBOM, VEX ou digest OCI ausente como evidência presente.

## 8. Gates

Aplicar ao lote alterado. Reutilizar a medição do tracker §8.14 enquanto o
código daquele item não mudar. Naquela medição, `pytest tests/mcp_docker/ -q`
terminou em 157 passed, o teste da página MCP em 26 passed, `ruff check .`
passou e `basedpyright nanobot` ficou no baseline do HEAD limpo. A suíte
completa tinha as mesmas quatro falhas ambientais do HEAD limpo.

```bash
cd /home/bill/Projects/nanobot
export UV_PROJECT_ENVIRONMENT=/home/bill/.local/share/percival-venv
uv run --no-sync python -m pytest tests/mcp_docker/ -q
uv run --no-sync ruff check .
uv run --no-sync basedpyright nanobot/mcp_docker/
git diff --check
```

`ruff format` não entra em nenhum lote. Teste local não fecha o gate remoto,
e esse gate está adiado por D-8.

## 9. Encerramento

O plano está concluído em 2026-11-30. W-23, W-24 e W-27 têm resultado
registrado. W-11 e W-12 estão diferidos. A issue da WebUI foi fechada na mesma
data por decisão do operador Bill Kopp, não por uma nova verificação dos
critérios da página.
