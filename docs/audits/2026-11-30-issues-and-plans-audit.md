# Auditoria — issues e planos do Stage-2 contra o estado real do código

**Data:** 2026-11-30
**Executor:** Positronic (execução técnica)
**Owner/decisor:** Bill Kopp (`bill.kopp.dev@gmail.com`), Positronic Bean Labs
**Checkout auditado:** `/home/bill/Projects/nanobot`, `main`, HEAD `558370f4`,
`git status` limpo, `main` 4 commits à frente de `origin/main` (`2e7d7f74`)
**Escopo:** `docs/issues/` (1 arquivo) e `docs/plans/` (2 arquivos)
**Natureza:** evidência de auditoria. Não é ADR, não é decisão, não autoriza
publicação, deploy, mutação de runtime ou promoção.

**Encaminhamento posterior (2026-11-30, revisão conjunta dos planos).** Uma
segunda passagem sobre `docs/plans/`, `docs/issues/` e este tracker aplicou as
correções de registro apontadas em §4.2 e §6, fixou a divisão de papel entre os
quatro documentos, moveu o item W-11 (agenda de CI) para o guia do owner e
atualizou a issue com a causa provável de §3.2. Ver §8.13 do tracker Stage-2.
As seções abaixo permanecem como o registro do que a auditoria encontrou — não
foram reescritas.

## 1. Método

Confrontação das alegações dos documentos com o código versionado em `558370f4`,
complementada por inspeção read-only do workspace IaC
(`/home/bill/Projects/positronic-bean-IaC`, HEAD `0cf089b`), do índice
`pblabs-mcp-index` (HEAD `df0828f`) e do estado real do daemon Docker local.

- Leitura integral dos três documentos auditados.
- Inspeção de código com referências `arquivo:linha`.
- Execução de suítes focadas no ambiente `UV_PROJECT_ENVIRONMENT=/home/bill/.local/share/percival-venv`.
- Consulta read-only ao GitHub Actions (`GH_CONFIG_DIR=/home/bill/.config/gh`).
- `docker ps` / `docker inspect` read-only. Nenhuma mutação de runtime.

## 2. Veredito geral

| Documento | Veredito |
|---|---|
| `docs/issues/closed/2026-11-01-mcp-docker-ui-status-load-error.md` | **NÃO solucionada** na data desta auditoria: dois dos quatro critérios não estavam satisfeitos. **[Fechada em 2026-11-30]** por decisão do operador Bill Kopp e movida para `docs/issues/closed/`. |
| `docs/plans/closed/01-2026-10-27-stage-2-remediation-plan.md` | **Executado substancialmente; registro desatualizado.** 8 das 12 ações estão confirmadas no código, 4 parciais, 0 refutadas. O que resta são lacunas reais (não falsas alegações) mais afirmações do tracker que não reproduzem mais. |
| `docs/plans/closed/02-2026-10-29-stage-2-owner-actions-guide.md` | **Executado.** As 6 ações do owner estão executadas ou superadas. Duas afirmações estão defasadas em relação ao estado atual da IaC e do índice. |

Nenhuma ação foi refutada: não há alegação de implementação que o código
contradiga. As divergências são de **evidência desatualizada**, de **lacuna
objetiva** e de **instabilidade de gate não registrada**.

## 3. A issue: WebUI não carrega o status dos MCPs

### 3.1 Critérios de resolução

| Critério | Veredito | Evidência |
|---|---|---|
| Rota responde com snapshot coerente, erro diagnóstico sanitizado, estados obsoletos identificados | **PARCIAL** | O backend produz diagnóstico rico: `service.py:65-81` (`broker_problem`) distingue 9 razões sanitizadas; `service.py:120-125` anexa `observationError` por servidor; a UI marca stale como "Data outdated; refresh failed" (`McpContainersPage.tsx:33`). Mas a **rota não isola exceções**: `settings_routes.py:408-409` não envolve `self._mcp_docker.list()` em `try`, e `service.py:91-92` executa `recover_pending()` e `config.load()` fora de qualquer `try`. |
| Refresh, polling e retry não deixam a página presa no alerta | **SATISFEITO** | `McpContainersPage.tsx:74` executa `setError(null)` no sucesso; o polling é `setInterval` de 30 s (`:11`, `:95`); há botão Retry (`:134`). |
| Falha precisa quando a API não retorna | **NÃO SATISFEITO** | `McpContainersPage.tsx:76-82` só distingue 401 de "tudo o mais". Timeout, 5xx, erro de transporte e erro de parsing produzem o mesmo texto genérico "Could not load Docker MCP status. Try again.". O diagnóstico que o backend já produz não é usado neste caminho. |
| Chamadas concorrentes abaixo do timeout de 20 s, com latência e discoveries documentadas | **PARCIAL** | O cache read-only de 10 s existe (`broker.py:55` `_OBSERVATION_CACHE_TTL_S = 10.0`, aplicado em `:715-723`) e há teste de concorrência (`tests/mcp_docker/test_broker_call_lifecycle.py:132`, 4 observadores → 1 discovery). Não há medição de latência documentada; a evidência da própria issue registra respostas 200 de 4.997–6.583 ms. |
| Testes focados da rota e da WebUI passam; sem alteração de pin/config para encobrir | **SATISFEITO** | `tests/mcp_docker/test_routes.py:192` (`test_observational_list_is_webui_authenticated_and_fails_closed_when_broker_is_offline`); 19 casos em `webui/src/tests/mcp-containers.test.tsx`, incluindo `:389` (erro genérico + Retry) e `:442` (401 ≠ erro genérico). |

### 3.2 Mecanismo de causa identificado

A issue declara "causa ainda não determinada". A auditoria localizou no código um
caminho de contenção que produz exatamente o sintoma relatado — MCPs `running`/
`connected`, gateway e broker saudáveis, e a página no alerta genérico.

Cadeia:

1. `_admit_mcp_request` (`broker.py:73-104`) serializa as chamadas MCP por
   servidor e segura o `server.lock` durante toda a execução. Para os métodos
   longos (`tools/call`, `resources/read`, `broker.py:56`) o lock é retido
   por até **150 s** (`broker.py:54` `_MCP_LONG_REQUEST_TIMEOUT_S = 150.0`).
2. A observação do mesmo servidor adquire **o mesmo lock** (`broker.py:715`
   `with server.lock:`) e não tem timeout de aquisição.
3. O cache de 10 s é consultado **depois** de adquirir o lock
   (`broker.py:715` → `:716-720`), portanto uma observação bloqueada nem
   consegue servir o snapshot em cache.
4. `DockerMcpService.list()` observa os servidores **sequencialmente**
   (`service.py:108-125`), cada chamada com timeout de 30 s do cliente do
   broker (`client.py:55`).
5. O cliente WebUI aborta em **20 s** (`webui/src/lib/api.ts:54`
   `API_READ_TIMEOUT_MS = 20_000`), antes do cliente do broker.

Consequência: enquanto uma chamada longa estiver em voo em um servidor, o
snapshot da WebUI estoura 20 s, o navegador exibe o alerta genérico e o
gateway continua operando — o gateway termina a requisição depois, sem que o
cliente esteja mais esperando. Isso é consistente com as respostas 200 de
5–7 s registradas na issue (caminho que não estoura) e com o alerta aparecer
mesmo com tudo saudável.

**Não há teste cobrindo "observação bloqueada atrás de uma `tools/call` em
voo"**. `test_wait_for_server_lock_is_inside_deadline`
(`tests/mcp_docker/test_broker_call_lifecycle.py:97`) cobre o lado da
requisição, não o lado da observação.

## 4. O tracker Stage-2

### 4.1 Estado por ação

| Ação | Veredito | Lacuna ou divergência |
|---|---|---|
| A-001 | **CONFIRMADO** | `recover` grava o store interno antes de `_remove()` recusar (`broker.py:903-910`); `_start_stopped` revalida `owner`/`managed-by`/`server-id` mas não `instance-id` (`:427-429`). |
| A-002 | **PARCIAL** | O gate "Engine 27.x continua gate, sem override para esconder falha" é violado no caminho de CI: `scripts/percival-f2-docker-smoke.sh:52,70,78` passa `PERCIVAL_DISPOSABLE_ENGINE29=1` ao gateway e ao broker, enquanto o job verifica o daemon em 27.5.1 (`ci.yml:487-489`). Além disso `ci.yml:118` não inclui `scripts/percival-i2-runtime-smoke.py` no filtro de paths, então editar só esse arquivo não dispara os jobs `docker`/`mcp-broker`. |
| A-003 | **CONFIRMADO** (residual) | `SessionPolicy.log_content` tem default `True` (`nanobot/session/manager.py:170`); com isso `nanobot/agent/runner.py:216-227` ainda registra preview de follow-ups em INFO. O tracker registra a posição de Bill como "sem opt-in de conteúdo" (§6.1 linha 309) — a semântica diverge e precisa de decisão escrita. |
| A-004 | **PARCIAL** | `README.md:103-121,152` ainda instrui `curl … HKUDS/nanobot/main/scripts/install.sh \| sh` e `git clone HKUDS/nanobot`. Job WebUI continua em Bun **1.3.6** (`ci.yml:250`) enquanto o tracker alinha tudo a 1.4.4. `@types/bun` está em caret (`tui/package.json:16`). O download implícito no launcher/packaging, os dois documentos removidos e o mapa de proveniência estão conforme. |
| A-005 | **CONFIRMADO** | `save_config` → `_write_text_atomic(force_mode=0o600)` (`nanobot/config/loader.py:162-222`, `nanobot/utils/helpers.py:600-632`); backups 0700/0600 (`nanobot/mcp_docker/service.py:922-947`); reparo 0644→0600 testado (`tests/config/test_config_atomic_save.py:23-42`). |
| A-006 | **CONFIRMADO** | `ruff check scripts/d11/` passa; `class D9Rehearsal(Rehearsal):  # noqa: F821` é símbolo injetado pelo loader (`scripts/d11/skill_rehearsal.py:26,153`); floats com `pytest.approx` (`tests/access/test_controller.py:174-183`); `ruff check .` no CI (`ci.yml:199-201`); nenhum `ruff format` em script ou CI. |
| A-007 | **PARCIAL** | Inventário, sanitização e saved/observed/connectivity confirmados (`nanobot/mcp_docker/inventory.py`, `service.py:155-171`, `broker.py:763-774`); `stopped` é estado, não falha (`broker.py:765-767`). Falta o critério "datado": as chaves de topo do JSON (`containers, images, readOnly, redaction, references, schemaVersion`) **não têm timestamp de geração**. |
| A-008 | **PARCIAL** | Todo o código conferido: base `debian:trixie-slim` pinada (`Dockerfile:54`), backport OpenSSH 10.6p1 (`Dockerfile:16-52`), hardening do broker (`Dockerfile.mcp-broker:19`: `chmod u-s /usr/bin/mount` + remoção de `nsenter`/`infocmp`), remoção de `Archive::Tar` e helpers git/libcurl (`Dockerfile:107-115`), `nanobot-ai 0.1.0` inalterado e `pypdf 6.21.4` no lock. **Os artefatos de scan/SBOM/VEX citados em E10/E19/E20/E21 não existem mais no disco.** E a CI **não tem Trivy**: só gera SBOM (`ci.yml:379-390`), sem varredura por severidade nem gate de VEX. |
| A-009 | **PARCIAL** | Loader pinado por SHA, schemas 0.2 + `server.json`, env sem valores embutidos, aquisição por digest/plataforma sob policy independente com falha fechada, migração 1→2 com CAS/backup e downgrade recusado, export atômico/redigido, forma do schema 1 preservada, checker Compose read-only — **todos CONFIRMADOS** (`catalog.py:127-370`, `service.py:260-518`, `acquisition_policy.py:40-80`). Três gaps: (a) o exemplo de policy embarcado `docs/mcp-docker-acquisition-policy.example.json` está em 0600 e o loader o **rejeita** (exige não gravável); nada no repo faz o `chmod`; (b) `tools/list` não é paginado no broker (`broker.py:609-624`); (c) o `AgentMail` do índice está `draft`, não `manifest-approved`. |
| A-010 | **PARCIAL** | Correlação de ids, allowlist de `read/get`, templates, tool derivada read-only, deadlines 150 s/18 s, attach em 5 s, 180 s/190 s do gateway e default 30 s — **todos CONFIRMADOS** com os valores reais. Duas divergências: a contagem registrada de **272 passed** (§8.11) **não reproduz**: com exatamente os quatro arquivos listados são **227 passed**; e `tools/list` sem paginação. |
| A-011 | **PARCIAL** | O contrato de recusa está implementado na IaC e verificado (`scripts/preflight.py:81-114`, claim e writer lock globais do daemon, recusa **antes** do payload; `bootstrap/install.sh` como entrypoint canônico). Os testes da IaC passam (5 hoje; o guia registrava 2). **Nenhum teste no Percival consome `tests/mcp_docker/fixtures/a011/consumer.py`** — o critério "produto testa o contrato que controla" fica pela metade. E o tracker afirma que "o bundle P0-C completo ainda não existe": a IaC tem `scripts/bundle.py` (fetch, verificação de attestation, extração segura), `tests/test_bundle.py` e o ADR `2026-10-30-iac-a011-bundle-provenance.md`. |
| A-012 | **PARCIAL** | Mecanismo confirmado: drain de 25 s (`broker.py:1230`), `stop_grace_period: 30s` (`docker-compose.mcp-broker.yml:56`), SIGTERM/SIGINT com saída 1 no estouro do drain (`broker.py:1246-1263`), reconciliação sem duplicação (`broker.py:891-945`, `docker start` do mesmo contêiner). **Não há teste end-to-end** do ensaio de E8; só `tests/mcp_docker/test_broker_shutdown.py` exercita o drain isolado. |
| S2-NB-X01 | **PARCIAL** | `configure` exige `mounts` explícito (`service.py:1019-1027`), `None` = Full, exclusões/máscaras B23–B25 (`mount_policy.py:117-127`), confirmação tipada para ampliar mounts/rede (`service.py:1054-1063`) e `scope_change` no audit sem vazar path de host (`service.py:949-964`) — **CONFIRMADO**. O "teste do consumidor" é sintético: o catálogo tem `entries: []`, nenhum perfil real foi instalado. O `AgentMail` do índice não declara `*_FILE` para `AGENTMAIL_API_KEY`/`AGENTMAIL_INBOX_ID`, que a própria regra do `catalog.py:264-283` rejeitaria. |
| S2-NB-X02 | **NÃO VERIFICÁVEL AQUI** | Exige scan Trivy por candidato, SBOM, manifest digest OCI real, CI remoto no SHA exato e retorno por plano MCP. Nenhum desses artefatos existe. |

### 4.2 Afirmações do tracker que não reproduzem mais

| Local | Alegação | Estado real |
|---|---|---|
| §8.11 linha 1733 | "272 passed" em 4 arquivos nomeados | **227 passed** — reproduzido em `558370f4` com exatamente esses arquivos (`test_broker.py` 53 + `test_contract.py` 25 + `test_mcp_tool.py` 120 + `test_mcp_transient_retry.py` 29) |
| E22 linhas 1058-1064 | "os seis arquivos usam `manifest-approved`" | 5 de 6. `servers/agentmail/pblabs.app.yaml` está `review.status: draft` desde `ea9b8e4` |
| E22 linha 1065 e §8.3 item 26 | índice "sem remote", publicação/migração fora de escopo | O índice tem remote `bill-kopp-ai-dev/pblabs-mcp-index`; `origin/main` aponta para o mesmo commit que o `main` local |
| §6 linha 169 e E7 linha 297 | IaC "sem remote configurado" e "não contém `scripts/`, `bootstrap/` ou `tests/`" | A IaC tem remote `bill-kopp-ai-dev/positronic-bean-IaC` e contém `scripts/preflight.py`, `scripts/bundle.py`, `bootstrap/install.sh`, `tests/test_preflight.py`, `tests/test_bundle.py` |
| §8.3 linhas 1481-1483 | "o bundle P0-C completo ainda não existe e não foi instalado" | `scripts/bundle.py` existe na IaC com fetch, verificação de attestation e extração segura; o ADR de proveniência é de 2026-10-30. A instalação em host real continua não realizada |
| §1 linha 3 | "Data / revisão: 2026-11-01 / 2.1" | O §8.12 é de 2026-11-30; o cabeçalho não foi atualizado |
| §8.7 / §8.11 | gateway ativo nos candidatos `e4630dc` / `26cad20` | O gateway em execução está na revision `2e7d7f74` (`sha256:c84f8845dee3…`), revisão posterior. §8.7 e §8.11 estão defasados quanto ao runtime |

### 4.3 Estado real do runtime no momento da auditoria

11 containers ativos (uptime ~3 h): gateway e broker do core Compose (healthy),
5 MCPs Percival e 4 MCPs Positronic. `percival-mcp-notes` não existe mais.

| Container | `HostConfig.Memory` | Observação |
|---|---|---|
| `nanobot-nanobot-gateway-1` | 1073741824 (1 GiB) | §8.12 ainda sem efeito no runtime, como documentado |
| `nanobot-percival-mcp-broker-1` | 0 (sem limite) | idem |
| 5 × `percival-mcp-*` | 0 (sem limite) | idem |

Confirma o registro do §8.12: "nenhum contêiner foi recriado — os MCPs em
execução seguem sem limite até um `update-image`/`restart` explícito".

## 5. Estabilidade do gate remoto — achado não registrado

O tracker trata o CI remoto como evidência estável (E11, E15). O estado real
mostra o contrário.

**Falhas intermitentes.** Dos **10 últimos runs agendados**, **6 falharam**, todos
no job `MCP Docker broker smoke (Engine 27.5.1)` — o gate que sustenta A-002 e
A-010. Em 3 deles a assinatura é idêntica:

```
httpx.HTTPStatusError: Client error '409 Conflict' for url 'http://127.0.0.1:18081/mcp/f2weather'
AssertionError: ('mcp_percival_docker_f2weather_weather_convert_time', [], {'percival_docker_f2weather': 'failed'})
```

Origem no código: `broker.py:78-84` — a chave de requisição em voo é
`(server_id, Mcp-Session-Id, request_id)` e uma colisão devolve 409
"MCP request already in flight". O `Mcp-Session-Id` é lido do header do cliente
(`broker.py:1100`) e o broker o devolve **apenas** no `initialize`
(`broker.py:1044-1046`, `:1152-1153`), porque `_mcp_session` é atributo do
`Handler`, que é instanciado por requisição.

**Agenda parada.** Não há **nenhum** run no repositório desde **2026-11-11**
(verificado pela API de Actions, 0 runs em qualquer branch ou evento depois de
2026-11-11T12:00Z), embora o workflow esteja `active` e o Actions habilitado.
A agenda diária (`ci.yml:6`, `23 3 * * *`) não disparou por 19 dias. A causa
não foi investigada nesta auditoria.

**Commits locais sem CI.** Os 4 commits à frente de `origin/main` — incluindo o
§8.12 — **nunca foram enviados**: 0 runs para `558370f4`, `9d48c9c8`,
`73cfe894`, `25fc908b`.

**Último run verde:** `43009954018`, 2026-11-11, SHA `2e7d7f74` (HEAD de
`origin/main`), com todos os jobs aprovados, incluindo Terminal UI e WebUI.

## 6. O guia de ações do owner

| Ação | Veredito |
|---|---|
| 1 — CI remoto | **Executada**, com a reconciliação de E15 confirmada. Evidência nova: run verde `43009954018` (2026-11-11) em `2e7d7f74`, 6 falhas em 10 agendados e nenhum run desde 2026-11-11 (§5). |
| 2 — Manager autenticado | **Executada.** §8.9/§8.10 registram a pinagem do AgentMail e o teste funcional; o runtime avançou desde então (gateway em `2e7d7f74`). A anomalia de audit com dois `committed` para um `started` permanece registrada e não tem correção no código. |
| 3 — C01/C03 | **Executada.** Confirmado na IaC: `docs/agent-runtime-contract.md` e `docs/mcp-app-contract.md` com "base content approved by Bill on 2026-10-29", revision `0.2-approved`. |
| 4 — A-011 | **Executada na IaC.** `scripts/preflight.py`, `bootstrap/install.sh`, `docs/preflight.md`; `python -m unittest discover -s tests -p 'test_preflight.py'` → **5 passed**. O bundle P0-C também foi implementado depois do registro do tracker. |
| 5 — C02 | **Executada.** ADR `docs/decisions/2026-10-29-iac-c02-percival-executor-transport.md`, "Revision: 0.2-approved, 2026-10-29". |
| 6 — Índice `pblabs-mcp-index` | **Superada.** O guia dizia para não criar repo nem escolher cópia por inferência; o tracker posterior definiu o path, e o índice hoje tem remote e está publicado. `catalog.yaml` continua `entries: []` e o `AgentMail` está em `draft`. |

## 7. Contratos compartilhados não propagados

O §8.12 introduziu um limite de memória no contrato de runtime do Percival
(`docs/agent-runtime-contract.md:34` "Memory bounds") e no compose do broker
(`PERCIVAL_MCP_MEMORY_LIMIT_MB`). A cópia do mesmo contrato na IaC
(`docs/agent-runtime-contract.md`, HEAD `0cf089b` de 2026-11-24) **não menciona
memória, `memory.max` nem teto de recursos**, e a IaC — dona do compose de
deploy — não conhece a variável nova. O contrato compartilhado está divergente
entre os dois repositórios.

## 8. Divergências e riscos, por materialidade

1. **Contenção do `server.lock` entre chamada longa e observação** — mecanismo
   de causa provável da issue da WebUI, sem teste que o cubra (§3.2).
2. **Job `MCP Docker broker smoke` falhando em 6 de 10 runs agendados**, com
   409 "already in flight" do broker. O gate remoto de A-002/A-010 não é
   estável e a instabilidade não está registrada no tracker (§5).
3. **Nenhum run de CI desde 2026-11-11**, com Actions habilitado e workflow
   ativo (§5).
4. **`tools/list` não paginado** no broker (`broker.py:609-624`): servidor com
   muitas tools é visto parcialmente — lacuna funcional entre os critérios de
   A-010.
5. **Override de Engine 29 ativo no caminho de CI**
   (`scripts/percival-f2-docker-smoke.sh:52,70,78`) — viola o critério explícito
   de A-002 ("sem override para esconder falha").
6. **Policy de aquisição example rejeitada pelo próprio loader**: o arquivo
   embarcado está em 0600 e o loader exige arquivo não gravável; nada no repo
   faz o `chmod`, então o primeiro `acquire` real falha fechado com 403 sem
   diagnóstico para o operador.
7. **Nenhum teste do Percival consome a fixture `a011`** e **não há teste
   end-to-end de A-012** — dois critérios de aceite sem cobertura automatizada.
8. **Divergência de contrato entre Percival e IaC** sobre o teto de memória (§7).
9. **Afirmações desatualizadas** no tracker e no guia (§4.2, §6).
10. **Default `log_content=True`** permite conteúdo em log INFO, divergente da
    posição de Bill registrada em §6.1.

## 9. O que permanece sob decisão do owner

Esta auditoria não altera runtime, não publica, não promove e não edita o
tracker. Permanecem em aberto:

- Recriar os contêineres MCP em execução sob o teto do §8.12, ou manter o
  legado ilimitado.
- Se a instabilidade do `MCP Docker broker smoke` deve ser tratada como bug de
  produto (a colisão de chave de requisição) antes de novo gate de release.
- Causa da parada da agenda de CI desde 2026-11-11.
- Decisão escrita sobre o default de `log_content`.
- Reativação ou correção da agenda de CI e push dos 4 commits locais.
- Propagação do limite de memória ao contrato e ao compose da IaC.
- Correção das afirmações desatualizadas do tracker e do guia, e a reconciliação
  do `AgentMail` no índice.

## 10. Reprodutibilidade

Ambiente de execução: `UV_PROJECT_ENVIRONMENT=/home/bill/.local/share/percival-venv`
(Python 3.12). Comandos:

```bash
cd /home/bill/Projects/nanobot
export UV_PROJECT_ENVIRONMENT=/home/bill/.local/share/percival-venv
uv run --no-sync python -m pytest \
  tests/mcp_docker/test_broker.py tests/mcp_docker/test_contract.py \
  tests/tools/test_mcp_tool.py tests/agent/test_mcp_transient_retry.py -q
# 227 passed, 4 warnings in 1.96s

export GH_CONFIG_DIR=/home/bill/.config/gh
gh run list --repo p-bean-labs/percival --event schedule --limit 10
gh run view 42807263178 --repo p-bean-labs/percival --log-failed
```

O repositório mudou de nome e de dono em 2026-12-11: é o mesmo repositório
antes `bill-kopp-ai-dev/nanobot`, agora `p-bean-labs/percival`. Os comandos
acima usam o nome atual e o run `42807263178` continua acessível nele.

Verificações read-only de runtime:

```bash
docker inspect --format '{{.HostConfig.Memory}}' nanobot-nanobot-gateway-1
docker inspect --format '{{.Image}} {{index .Config.Labels "org.opencontainers.image.revision"}}' \
  nanobot-nanobot-gateway-1
```
