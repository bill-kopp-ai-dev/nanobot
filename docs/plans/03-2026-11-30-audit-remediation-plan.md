# Plano de remediação — achados da auditoria de issues e planos (2026-11-30)

**Data / revisão:** 2026-11-30 / 1.1 — revisão conjunta dos três documentos de plano
**Posição na sequência de execução:** **03 de 03** — execução técnica. Depende do
estado registrado no passo 01 (tracker) e das decisões D-1…D-8 do passo 02
(guia do owner); a ordem interna dos lotes está na §5.
**ID / estado:** S2-NB-AR (remediação de auditoria) — em execução parcial; W-25,
W-26 e W-28 concluídos (correções de registro), W-21 e W-07 concluídos por
decisão do owner (D-2 e D-3), e W-01…W-04, W-06, W-08 e W-14…W-18 implementados
aguardando verificação remota (§9.1).
**Checkout executor:** `/home/bill/Projects/nanobot`, `main`, HEAD `558370f4`
**Responsável:** Bill Kopp é o único owner, trabalhador, decisor e signatário do
Percival, das aplicações MCP relacionadas e da infraestrutura IaC da Positronic
Bean Labs; executor técnico: Positronic.
**Contato:** `bill.kopp.dev@gmail.com`; site `labs.positronicbean.com` (em
desenvolvimento).

**Origem:** [auditoria de 2026-11-30](../audits/2026-11-30-issues-and-plans-audit.md).

**Natureza e subordinamento.** Este plano **não** é um tracker novo e **não**
substitui o [tracker Stage-2](closed/01-2026-10-27-stage-2-remediation-plan.md), que
continua sendo o registro mestre da campanha e o lugar das decisões e da
evidência. Este documento é o **plano de execução** dos achados da auditoria; o
tracker o referencia em §8.13. Cada item aqui aponta para a ação de origem
(A-001…A-012, S2-NB-X01/X02) ou para a issue affected, para que o mesmo
resultado não seja registrado duas vezes. Nada aqui autoriza publicação,
deploy, mutação de runtime ou promoção de release.

## 1. Objetivo

Eliminar as lacunas objetivas e as instabilidades que a auditoria encontrou
entre as alegações documentadas e o estado real do código, e fechar os critérios
de aceite que hoje dependem de afirmação sem cobertura automatizada.

Prioridade é a do achado de origem, não uma nova classificação.

### 1.1 Onde cada coisa mora

A revisão conjunta de 2026-11-30 dos documentos de plano fixou esta divisão, para
que nenhum achado tenha dois donos e nenhuma decisão tenha dois registros:

| Documento | Papel | Não contém |
|---|---|---|
| **01** — [tracker Stage-2](closed/01-2026-10-27-stage-2-remediation-plan.md) | Registro mestre da campanha: decisões (R-*, D-*), evidência (E1–E27), estado por ação, política de escopo. | Lista de tarefas executáveis; checklist operacional. |
| **02** — [guia do owner](02-2026-10-29-stage-2-owner-actions-guide.md) | Ações que exigem conta, organização, política ou decisão do **owner**: CI, quota, aprovação de conteúdo, contratos que dependem de decisão. | Itens de código executáveis pelo Positronic; narrativa histórica já superada. |
| **03** — Este plano | Itens de **execução técnica** derivados da auditoria, com as decisões reservadas ao owner apontadas para o tracker. | Decisões tomadas; evidência de execução (que vive no tracker). |
| — — [Issue da WebUI](../issues/2026-11-01-mcp-docker-ui-status-load-error.md) | Registro do defeito e dos seus critérios de resolução. | Investigação e plano de correção — que vivem no Lote 1 deste plano. |

Os números são as posições na sequência de execução, definidas na §1.1 do
tracker. A issue não entra na sequência: ela é o defeito, não um passo.

Um item aparece em **um** documento como tarefa. Cross-referência é o mecanismo de
ligação; duplicar o item é o mecanismo de divergência. Quando uma decisão for
tomada, ela sobe para §8.3 do tracker com o mesmo ID; aqui fica apenas o estado
pendente.

### 1.2 Onde cada item é executado

| Repositório | Itens | Observação |
|---|---|---|
| Percival (este checkout) | W-01…W-10, W-12…W-23, W-25, W-26, W-28 | Código, testes, CI, docs e compose do produto. |
| `pblabs-mcp-index` (externo) | W-24 | Manifesto do AgentMail; repo do índice, não deste. |
| IaC (externo) | metade de W-27 | Cópia do contrato compartilhado e compose de deploy; repo da IaC. |
| Conta/organização do owner | W-11 | Movido para o [guia do owner](02-2026-10-29-stage-2-owner-actions-guide.md) §1.4. |

Itens em repositório externo produzem **contrato compartilhado**, nunca cópia de
código do produto (limite de arquitetura do `AGENTS.md`). A evidência de
execução de qualquer item é registrada no tracker, com o SHA do repositório
correspondente.

## 2. Restrições e invariantes

A fonte primária destas invariantes é o `AGENTS.md` do repositório e
`.agent/workflow.md`; a lista abaixo é o recorte que governa os itens deste
plano, sem substituí-las.

- A forma persistida de `tools.mcpDocker` (schema 1) não muda. Schema 2 só via
  migração CAS explícita com backup.
- Metadata de catálogo **nunca** concede confiança ou privilégio de runtime: um
  manifesto pode apenas **restringir**.
- Ownership fail-closed: labels `owner`/`managed-by`/`server-id`/identidade de
  instância ausentes ou divergentes são recusadas **antes** de qualquer mutação.
- Estados guardados **não** são apresentados como atuais quando a leitura
  falhou.
- Não executar `ruff format` (`AGENTS.md` prevalece sobre `CONTRIBUTING.md`).
- Não há owner externo, handoff ou aceite de terceiro. Uma decisão de Bill
  registrada uma vez cobre os artefatos explicitamente listados.
- Reutilizar evidência que ainda se aplica; reexecutar apenas quando código,
  dependência, ambiente, candidato ou risco mudarem (`.agent/workflow.md`).
- Nenhum teste novo sem caminho alcançável e contrato real a proteger.

## 3. Diagnóstico — cinco causas raiz

Os 28 itens deste plano decorrem de cinco causas. Corrigir a causa resolve
vários itens de uma vez; corrigir item a item sem a causa produz remendo.

**Legenda de estado.** Um item marcado **(movido)** não é executado aqui: o
documento indicado é o dono da tarefa. Um item marcado **(concluído)** já
satisfaz o critério e saiu do escopo de execução ativo, mas permanece listado
para a trilha de auditoria. Itens sem marca estão **planejados**.

**C1 — Contenção entre chamada longa e observação.** `_admit_mcp_request`
(`broker.py:73-104`) retém `server.lock` por até 150 s durante `tools/call`; a
observação do mesmo servidor adquire **o mesmo** lock (`broker.py:715`) sem
timeout, e o cache de 10 s só é consultado **depois** de adquirir o lock
(`broker.py:715-720`). O cliente WebUI aborta em 20 s (`webui/src/lib/api.ts:54`)
antes do cliente do broker (30 s, `nanobot/mcp_docker/client.py:55`), e
`DockerMcpService.list()` observa os servidores **em sequência**
(`nanobot/mcp_docker/service.py:108-125`). Resultado: o snapshot estoura 20 s e a
página mostra o alerta genérico enquanto gateway, broker e MCPs seguem saudáveis.
→ Itens W-01, W-02, W-03, W-04, W-05.

**C2 — Identidade de sessão frágil no broker.** A chave de requisição em voo
é `(server_id, Mcp-Session-Id, request_id)` (`broker.py:78-84`). O `Mcp-Session-Id`
só existe depois do `initialize` (`broker.py:1044-1046`, `:1100`, `:1152-1153`) e o
contador de id do SDK MCP reinicia a cada `ClientSession`. Dois connects
concorrentes do mesmo servidor — disparados pelo hot reload após cada mutação
(`settings_routes.py:451,544,560`) — colidem na chave `("", 0)` e produzem
**HTTP 409**, que o SDK trata como falha de transporte e derruba o servidor
inteiro. Evidência direta no log do CI: `httpx.HTTPStatusError: Client error
'409 Conflict' for url 'http://127.0.0.1:18081/mcp/f2weather'`, logo após
`f2weather install: running` (run `42807263178`).
→ Itens W-06, W-07, W-08.

**C3 — Gate remoto instável e desatualizado.** 6 dos 10 últimos runs agendados
falharam no job `MCP Docker broker smoke (Engine 27.5.1)`; não há run desde
2026-11-11; o caminho de CI relaxa o gate de Engine
(`scripts/percival-f2-docker-smoke.sh:52,70,78`); o filtro de paths do CI não
cobre o harness de A-002 (`ci.yml:118`); a CI não tem Trivy, só SBOM
(`ci.yml:379-390`); e os 4 commits locais nunca foram enviados.
→ Itens W-09, W-10, W-11, W-12, W-13. A causa da parada da agenda depende de
quota/faturamento e de política de organização — acesso do owner — e por isso o
item W-11 foi transferido para o [guia do owner](02-2026-10-29-stage-2-owner-actions-guide.md)
§1.4, sem perder o vínculo com esta causa.

**C4 — Cobertura de aceite ausente.** Duas ações fecham por declaração, sem
teste: nenhum teste do Percival consome `tests/mcp_docker/fixtures/a011/consumer.py`
(A-011) e não há ensaio end-to-end do shutdown/recovery (A-012). O `tools/list`
do broker não é paginado e `_discover_collection` engole `BrokerError`, confundindo
falha de transporte com "capacidade ausente".
→ Itens W-14, W-15, W-22, W-23, W-24.

**C5 — Registro e contrato divergentes.** Afirmações do tracker e do guia não
reproduzem (§4.2 da auditoria); o limite de memória introduzido no §8.12 não foi
propagado ao contrato compartilhado na IaC, que é dona do compose de deploy; e o
default de `log_content` permite conteúdo em log INFO, divergente da posição de
Bill registrada em §6.1 do tracker.
→ Itens W-16, W-17, W-18, W-19, W-20, W-21, W-25, W-26, W-27, W-28.

## 4. Lotes de trabalho

### Lote 1 — Issue da WebUI: contenção, diagnóstico e observabilidade

**W-01 — A observação não pode bloquear além do orçamento do cliente.**
Substituir a aquisição sem timeout de `server.lock` em `broker.py:715` por
aquisição **limitada**; ao expirar, devolver o snapshot em cache marcado como
obsoleto (com `observedAt`) ou, sem cache, `dockerObservation: "unknown"` com
`observationError` sanitizado. Mover a consulta do cache **para antes** da
aquisição do lock, para que uma observação bloqueada ainda sirva o último
snapshot conhecido. Em `service.py:108-125`, observar os servidores
**concurrently** dentro de um orçamento total, em vez de em sequência, para que
o total da lista permaneça abaixo de 20 s mesmo com 6 servidores.
*Contrato a preservar:* estado guardado nunca é apresentado como atual; o
snapshot obsoleto é identificado explicitamente.
*Aceite:* (a) teste no broker que retém `server.lock` e afirma que `observe`
retorna dentro do orçamento, com estado `stale`/`unknown` e sem bloquear; (b) a
UI renderiza o estado obsoleto com o instante da observação e não o apresenta
como atual; (c) a lista completa de N servidores permanece abaixo do timeout
de 20 s no teste.
*Arquivos:* `nanobot/mcp_docker/broker.py`, `nanobot/mcp_docker/contracts.py`,
`nanobot/mcp_docker/service.py`, `nanobot/webui/settings_routes.py`,
`webui/src/lib/api.ts`, `webui/src/components/McpContainersPage.tsx`.

**W-02 — Estado de falha preciso na página.**
O backend já produz `brokerStatus{reason,message}` com 9 razões
(`service.py:65-81`) e `observationError` por servidor; a página os descarta
quando a requisição inteira falha (`McpContainersPage.tsx:76-82`). Classificar o
erro no cliente — 401, timeout, 5xx, transporte, resposta inválida — e exibir a
razão correspondente, mantendo o último snapshot bom visível e marcado como
desatualizado.
*Aceite:* um teste por classe de erro, incluindo que o snapshot anterior
permanece visível e marcado; a mensagem genérica deixa de ser o texto único.

**W-03 — A rota isola a falha do manager.**
`settings_routes.py:408-409` chama `self._mcp_docker.list()` sem `try`; um
`DomainError`/`BrokerUnavailableError` vira 500 cru. Envolver em tratamento
único e responder com `{error: {reason, message}}` sanitizado, reaproveitando
`broker_problem` (`service.py:65-81`), com status coerente (503 para indisponível,
502 para rejeição).
*Aceite:* teste de rota com broker indisponível e com rejeição; resposta
estruturada, nunca 500 cru; a WebUI mostra a razão.

**W-04 — Regressão de contenção.**
Teste que simula uma `tools/call` em voo e prova que a observação não estoura o
orçamento, que o snapshot em cache é servido marcado como obsoleto e que a
chamada seguinte ao mesmo servidor ainda funciona.
*Aceite:* o teste existe e falha contra o código anterior à mudança.

**W-05 — Latência e contagem de discoveries documentadas.**
Medir e registrar no tracker: tempo de `observe` por servidor, número de
`docker attach` por snapshot, orçamento por servidor e orçamento total da lista.
*Aceite:* números no tracker e no critério da issue; a issue só é fechada quando
este item e W-02, W-03 e W-04 estiverem verificados.

### Lote 2 — Identidade de sessão e requisições em voo (C2)

**W-06 — `initialize` não pode colidir com a deduplicação.**
O broker deve derivar a chave de sessão da sessão que **ele** atribuiu
(`self._mcp_session`, que persiste por conexão) e gerá-la **antes** de
`_admit_mcp_request`; e `initialize` deixa de participar da deduplicação de
"request already in flight" — é idempotente, sem efeito colateral, e reemitir
`initialize` em reconnect é o comportamento esperado do SDK. A deduplicação
**permanece** para `tools/call`, `resources/read` e `prompts/*`, onde o efeito
colateral importa.
*Contrato a preservar:* a deduplicação existe para impedir execução dupla de
tool com efeito colateral após retry do cliente; ela não pode ser relaxada para
`tools/call`.
*Aceite:* (a) dois `initialize` concorrentes para o mesmo servidor → ambos 200,
nenhum 409; (b) duas `tools/call` simultâneas com o mesmo id → 409 preservado;
(c) o smoke do CI executado N vezes consecutivas sem 409.

**W-07 — Uma colisão residual não pode derrubar a conexão do servidor.**
Hoje o 409 é interpretado pelo SDK como falha de transporte e o servidor inteiro
é marcado `failed` (log do CI: `failed to connect`). Com a decisão **D-3** do
owner (2026-11-30, tracker §8.3 item 28), a colisão residual passa a ser resposta
**HTTP 200 com erro JSON-RPC** (`-32000`), como o caminho de cancelamento já faz
(`broker.py:1181-1184`), em vez de 4xx. É mudança de contrato observável, aprovada
pelo owner. W-06 elimina a colisão que hoje causa a falha.
*Estado:* **concluído** — implementado em `broker.py` (`DuplicateRequestError`) e
coberto por `test_a_duplicate_request_is_refused_as_a_jsonrpc_error`. A
deduplicação permanece para `tools/call`, `resources/read` e `prompts/*`.

**W-08 — `Mcp-Session-Id` coerente em toda resposta que o transporta.**
Verificar e garantir que a resposta de qualquer método que carregue o header
devolva o mesmo id, e que a chave de deduplicação use a sessão conhecida pelo
broker e não apenas o header recebido.
*Aceite:* teste que abre duas conexões, faz `initialize` em ambas e confirma
chaves distintas; resposta de método seguinte devolve o mesmo id.

### Lote 3 — Gate remoto (C3)

**W-09 — O caminho de CI não pode relaxar o gate de Engine.**
`scripts/percival-f2-docker-smoke.sh:52,70,78` passa
`PERCIVAL_DISPOSABLE_ENGINE29=1` ao gateway e ao broker, enquanto o job
verifica o daemon em 27.5.1 (`ci.yml:487-489`). Remover o override do script
usado pelo CI; se o host local precisar dele, isolá-lo em um caminho distinto e
explícito, e fazer o job **falhar** se a variável estiver presente no ambiente.
*Contrato a preservar:* A-002 exige "Engine 27.x continua gate, sem override
para esconder falha".
*Aceite:* o job falha se `PERCIVAL_DISPOSABLE_ENGINE29` estiver definido; o broker
em Engine diferente de 27.x recusa a operação.

**W-10 — Filtro de paths do CI.**
`ci.yml:118` não cobre `scripts/percival-i2-runtime-smoke.py`; editar só o
harness de A-002 não dispara `docker`/`mcp-broker`. Incluir o arquivo no filtro
que marca os jobs correspondentes.
*Aceite:* verificação de que uma alteração isolada no harness dispara os jobs.

**W-11 — Restaurar a agenda de CI e registrar a causa. (movido)**
Não há run desde 2026-11-11 (API de Actions: 0 runs depois de
2026-11-11T12:00Z), com Actions habilitado e workflow `active`. Verificar quota e
faturamento de Actions, política da organização, estado de inatividade do
repositório, validade do cron e qualquer evento de organização. Restaurar a
agenda.
*Aceite:* um run agendado dispara e conclui; a causa está registrada no tracker.
*Dono da tarefa:* **[guia do owner §1.4](02-2026-10-29-stage-2-owner-actions-guide.md)** —
a verificação de quota, faturamento e política de organização exige conta e
acesso do owner; o executor técnico não tem essa visibilidade. O item não é
removido do plano: se a causa for uma decisão de política, ela sobe para §8.3 do
tracker (ver D-8).

**W-12 — Gate de Trivy e SBOM na CI.**
A CI só gera SBOM (`ci.yml:379-390`); o critério de A-008 exige scan de todas as
severidades ligado a SHA/image ID e data da DB. Adicionar step de scan por
candidato, preferindo artefato que não monte o socket Docker, publicando o JSON
como artifact. **A severidade que falha o build, e a existência de uma lista de
exceções versionada, são decisão do owner** (ver §6, D-4). Scan não aprova VEX
nem release.
*Aceite:* o run produz o JSON de scan ligado ao SHA e ao image ID, com versão do
scanner e data da DB; a política de falha corresponde à decisão registrada.

**W-13 — Destino dos 4 commits locais.**
Os commits `558370f4`, `9d48c9c8`, `73cfe894`, `25fc908b` nunca foram enviados
(0 runs) e o §8.12 jamais passou por CI. Push é decisão do owner (ver §6, D-5).

### Lote 4 — Lacunas funcionais de código (C4, C5)

**W-14 — `tools/list` paginado.**
`broker.py:609-624` faz uma única chamada sem cursor, enquanto
`_discover_collection` já pagina por `nextCursor` (`broker.py:650-678`). Espelhar
o mecanismo. Um servidor com muitas tools é hoje visto parcialmente.
*Aceite:* fixture de duas páginas → todas as tools descobertas; cursor inválido
ou repetido → erro.

**W-15 — Falha de transporte não pode virar "capacidade ausente".**
`_discover_collection` engole `BrokerError` (`broker.py:660-661`). Propagar o
erro de transporte e reservar o tratamento silencioso para "não suportado".
*Aceite:* teste em que um erro de transporte no `resources/list` é propagado, e
um servidor sem suporte continua sendo tratado como ausente.

**W-16 — `TimeoutExpired` no encerramento do attach.**
`proc.wait(timeout=5)` (`broker.py:590-591`) pode lançar `subprocess.TimeoutExpired`,
que não é subclasse de `OSError` e não é capturado pelo `except (OSError,
ValueError)` de `broker.py:568` — mascara o erro original. Capturar e marcar
`transport_uncertain`, como o caminho de timeout já faz (`broker.py:580-584`).
*Aceite:* teste com subprocesso que não encerra.

**W-17 — `recover` não pode mutar o store interno antes de recusar.**
`broker.py:903-910` grava `_STORE[server_id]` e `server.active/disabled` antes de
`_remove()` recusar por ownership. Reordenar: a recusa vem antes de qualquer
escrita.
*Aceite:* teste de `recover` sobre contêiner alheio que verifica que o store
interno não foi alterado.

**W-18 — `_start_stopped` deve revalidar a identidade de instância.**
`broker.py:427-429` revalida `owner`/`managed-by`/`server-id`, mas não
`instance-id`; o predicado completo só existe em `_inspect` (`broker.py:240-264`).
Aplicar o predicado completo.
*Aceite:* teste de `reconcile` com `instance-id` divergente → recusa.

**W-19 — Exemplo de policy de aquisição utilizável.**
`docs/mcp-docker-acquisition-policy.example.json` está em 0600 e o loader o
**rejeita** (`acquisition_policy.py:50-51` exige arquivo não gravável; o contrato
exige 0444, `docs/mcp-manager-contract.md:30-31`). Nada no repo faz o `chmod`,
então o primeiro `acquire` real falha fechado com 403 sem diagnóstico para o
operador. Acrescentar ao runbook e ao contrato a etapa de provisionamento
explícita (cópia + `chmod 0444`), e incluir o modo exigido na mensagem do loader.
*Aceite:* o comando documentado produz um arquivo aceito pelo loader; a mensagem
de erro cita o modo esperado.

**W-20 — Inventário datado.**
As chaves de topo do artefato de inventário (`nanobot/mcp_docker/inventory.py`)
não têm timestamp de geração, e o critério de A-007 exige "datado". Acrescentar
`generatedAt` em UTC.
*Aceite:* o artefato traz `generatedAt`; o teste cobre.

**W-21 — Default de `log_content`.**
`SessionPolicy.log_content` tinha default `True`
(`nanobot/session/manager.py:170`); com isso `nanobot/agent/runner.py:216-227`
registrava preview de follow-ups em INFO, divergente da posição de Bill registrada
em §6.1 do tracker ("sem opt-in de conteúdo"). **Decisão do owner D-2**
(2026-11-30, tracker §8.3 item 27): default `False` — conteúdo chega aos logs
somente por opt-in explícito.
*Estado:* **concluído** — default alterado e teste reconciliado: a asserção
anterior codificava o default antigo; o teste agora parametriza a política
(`transient`, `durable`, `opt-in`) e foi validado nos dois sentidos, falhando com
o default antigo.

### Lote 5 — Cobertura de aceite que falta (C4)

**W-22 — Teste do Percival que consome a fixture `a011`.**
O critério de A-011 é "produto testa o contrato que controla"; hoje o grep por
`a011` em `tests/` devolve apenas o diretório da fixture. Escrever um teste no
Percival que execute `tests/mcp_docker/fixtures/a011/consumer.py` contra um
duplo de Docker que implemente o contrato de claim e de writer lock — sem tocar
em daemon real — provando: recusa do segundo writer, recusa da segunda
identidade e estado inalterado após a recusa. O teste da IaC continua provando o
preflight real; a bridge entre os dois é o contrato agreed.
*Aceite:* o teste existe, cobre os três pontos e usa a fixture que a IaC consome.

**W-23 — Ensaio end-to-end de A-012 como artefato versionado.**
O ensaio de E8 foi manual em DinD e o `results.json` não é versionado. Promover o
cenário a um script executável e versionado, no padrão de
`scripts/percival-i2-runtime-smoke.py`, com comando canônico documentado e
execução restrita a daemon descartável. Registrar: chamada em voo, SIGTERM,
drain, código de saída, restart, reconciliação e instância única.
*Aceite:* o comando existe, roda em DinD descartável e produz resultado
reproduzível; o critério de A-012 passa a ter evidência repetível.

**W-24 — Manifest do AgentMail no índice.**
`servers/agentmail/pblabs.app.yaml` está em `review.status: draft` desde
`ea9b8e4`, e `AGENTMAIL_API_KEY`/`AGENTMAIL_INBOX_ID` não declaram referência
`*_FILE` — a própria regra de `catalog.py:264-283` as rejeitaria. No repositório
`pblabs-mcp-index`: declarar os paths de secret-file e o perfil, como já feito
para os outros cinco. A promoção de `draft` para `manifest-approved` é
**decisão do owner**.
*Repositório:* `pblabs-mcp-index` (externo). O Percival não edita o índice; o
que o Percival consome é o contrato, não uma cópia do manifesto.

### Lote 6 — Registro, contrato e coerência entre repositórios (C5)

**W-25 — Corrigir as afirmações do tracker que não reproduzem.**
Oito afirmações listadas em §4.2 da auditoria: contagem de testes (272 → 227
com o escopo declarado, ou registrar o escopo que produz 272); "os seis manifests
usam `manifest-approved`" (5 de 6; AgentMail em `draft`); "o bundle P0-C completo
ainda não existe" (existe `scripts/bundle.py` na IaC, com attestation); "índice
sem remote" e "IaC sem remote"; cabeçalho §1 (data/revisão desatualizado);
§8.7/§8.11 (runtime em revision `2e7d7f74`, não nos candidatos registrados);
E22 (cinco de seis). Registrar a correção com o valor verificável, sem apagar a
evidência histórica.
*Aceite:* cada afirmação corrigida aponta para a evidência que a substitui.
*Estado:* **concluído** em 2026-11-30 — as oito afirmações foram corrigidas no
tracker com marcador `[Corrigido em 2026-11-30]` no ponto original e o valor
verificável, sem apagar a evidência histórica (cabeçalho §1, §6, E7, E22, §8.2
E1/E5, §8.3 itens 19 e 26, pendências técnicas, §8.7/§8.11 e a contagem de
testes).

**W-26 — Corrigir o guia do owner.**
§4: a IaC **tem** `scripts/`, `bootstrap/` e `tests/` (5 testes no preflight, não
2) e o bundle existe; §3 item 4 e item 6: o índice tem remote e está publicado.
*Aceite:* o guia reflete o estado verificado.
*Estado:* **concluído** em 2026-11-30 — as afirmações defasadas foram corrigidas
no guia e a §1 foi reaberta com o estado real do gate remoto.

**W-27 — Propagar o contrato de memória para a IaC.**
O §8.12 introduziu "Memory bounds" no `docs/agent-runtime-contract.md` do
Percival (`:34`) e `PERCIVAL_MCP_MEMORY_LIMIT_MB` no compose do broker. A cópia
na IaC (HEAD `0cf089b`, 2026-11-24) **não menciona memória**, e a IaC — dona do
compose de deploy — não conhece a variável. Alinhar o contrato compartilhado e o
compose de deploy, com o mesmo default (1024 MiB).
*Aceite:* o contrato da IaC tem a seção equivalente; o compose de deploy passa a
variável ao broker; uma verificação de coerência entre os dois contratos existe.
*Dependência:* o valor final do teto depende de D-6.
*Repositório:* os dois lados — a cópia do contrato compartilhado e o compose de
deploy são da **IaC**; o `docs/agent-runtime-contract.md` deste checkout é a
fonte que a IaC espelha. A verificação de coerência compara os dois, sem copiar
código do produto.

**W-28 — Referência cruzada tracker ↔ este plano.**
Acrescentar §8.13 ao tracker Stage-2 apontando para este plano, sem duplicar
conteúdo, e registrar aqui o inverso.
*Aceite:* as duas referências cruzadas existem; nenhum dos dois documentos
passa a ser o tracker da campanha.
*Estado:* **concluído** — §8.13 do tracker referencia este plano e a §1.2 deste
documento fixa a divisão de responsabilidade entre os documentos.

## 5. Sequenciamento e dependências

```
Lote 1 (W-01..W-05)  ─┐
                      ├─→ Lote 6 (W-25..W-28)
Lote 2 (W-06..W-08)  ─┤
Lote 3 (W-09..W-13)  ─┤
Lote 4 (W-14..W-21)  ─┤
Lote 5 (W-22..W-24)  ─┘
```

- **Lote 2 antes do Lote 3.** Sem W-06, o job que W-09/W-10/W-12 endures
  continua falhando de forma intermitente e a nova evidência de CI seria
  contaminada.
- **Lote 1 antes do Lote 6.** W-05 e W-01 alteram o que a issue e o tracker
  declaram; registrar antes de corrigir o registro evita dois passes.
- **Lote 4 e Lote 5 são paralelizáveis** entre si e com os demais.
- **W-27 depende de D-6** (valor final do teto no deploy).
- **W-12 e W-13 dependem de D-4 e D-5** (política de falha do scan; push).
- **W-11 é paralelo e externo aos lotes**: roda no guia do owner (§1.4) e não
  bloqueia nenhum item deste plano — mas a evidência de CI dos Lotes 2 e 3 só
  é interpretável depois que a agenda voltar a disparar.
- **W-28 está concluído** e **W-26 está concluído**; ambos saíram do caminho
  crítico. **W-25 está concluído** — é correção de registro e não altera código.

## 6. Decisões pendentes do owner

Nenhuma destas decisões é tomada por este plano. O registro único está no
[tracker Stage-2](closed/01-2026-10-27-stage-2-remediation-plan.md) §8.3.
**D-2 e D-3** estão nos itens 27 e 28. **D-1 e D-4…D-8** foram respondidas em
2026-11-30 e estão nos itens 29–34. O tracker 01 foi concluído. D-4 não escolhe
severidade agora: W-12 espera este plano e o guia do owner serem executados.

| ID | Decisão | Itens bloqueados | Consequência de não decidir |
|---|---|---|---|
| D-1 | Recriar os 11 containers em execução sob o teto do §8.12. Hoje todos têm `HostConfig.Memory = 0`. Nota operacional: `restart` (`broker.py:988-994`) e `update-image` **recriam** o container e aplicam o teto; `reconcile` sobre container legado **recusa** com "stopped MCP container resource limit mismatch" (`broker.py:441-443`) — comportamento intencional e já documentado. | decisão de runtime | A frota segue ilimitada; a próxima ação de `restart`/`update-image` pelo UI **muta o runtime** sob a política nova |
| D-4 | Política do gate de Trivy na CI: qual severidade falha o build e se há exceções versionadas | W-12 | A CI continua sem scan; o critério de A-008 segue não automatizado |
| D-5 | Enviar ou não os commits locais | W-13 | O §8.12 nunca passa por CI; o gate remoto não cobre a mudança de teto |
| D-6 | Valor final do teto no compose de deploy da IaC | W-27 | O contrato compartilhado permanece divergente entre os dois repositórios |
| D-7 | `draft` → `manifest-approved` do manifest do AgentMail, e declaração de `*_FILE` para `AGENTMAIL_API_KEY`/`AGENTMAIL_INBOX_ID` | W-24 | O manifesto continua fora do que a própria regra do `catalog.py` aceitaria |
| D-8 | A causa da parada da agenda de CI desde 2026-11-11 é investigada pelo owner no [guia §1.4](02-2026-10-29-stage-2-owner-actions-guide.md) (W-11); **se a causa for uma decisão de política**, ela sobe para esta lista | W-11 | O gate remoto continua parado |

**Regra de escalonamento.** Esta tabela guarda o estado **pendente** das
decisões. Quando uma decisão for tomada, ela é registrada uma única vez em
§8.3 do tracker Stage-2, com o mesmo ID e a lista explícita de artefatos
afetados; aqui ela passa a "decidida" com a referência ao registro. O plano não
vira um segundo registro de decisão.

## 7. Fora de escopo

A política de escopo da campanha é a do tracker Stage-2 (§1, §8.1 e a lista de
pendências de §8.3) e a do guia do owner; a lista abaixo é apenas o recorte
aplicável aos itens deste plano.

- Publicação de imagem, release, tag, pacote ou push de código sem D-5.
- Deploy, cutover, piloto, V-PILOT e promoção de release.
- Mutação de runtime sem D-1.
- Reabertura de decisões já tomadas (R-02 superseded por R-10, R-06, R-09,
  R-11, R-12; C01/C02/C03 aprovadas; R-LEAN).
- Restauração de trackers legados L*/D*.
- Qualquer item da auditoria que dependa de evidência externa ausente sem o
  artefato correspondente (SBOM, VEX, digest OCI real, claim no Registry).
- Re-escrita do tracker Stage-2 além do §8.13 e das correções de W-25.

## 8. Gates de execução

Aplicados por lote alterado, conforme `.agent/workflow.md` (reutilizar evidência
cujo pressuposto não mudou):

```bash
cd /home/bill/Projects/nanobot
export UV_PROJECT_ENVIRONMENT=/home/bill/.local/share/percival-venv

uv run --no-sync python -m pytest tests/mcp_docker/ -q      # baseline: 139 passed
uv run --no-sync ruff check .
uv run --no-sync basedpyright nanobot/mcp_docker/            # baseline: 0 errors
git diff --check
```

- Lote 1: acrescenta `tests/mcp_docker/` e os testes WebUI de
  `webui/src/tests/mcp-containers.test.tsx`.
- Lote 2: acrescenta `tests/mcp_docker/test_broker.py` e
  `tests/mcp_docker/test_broker_call_lifecycle.py`.
- Lote 3: o gate é o CI remoto no SHA exato, com o resultado por job registrado
  no tracker. Teste local não fecha este gate.
- Lote 4/5: testes focados por arquivo alterado.
- Lote 6: `git diff --check` e verificação de links/coerência entre os dois
  repositórios; nenhuma reconstrução de runtime.

`ruff format` não é executado em nenhum lote.

## 9. Critério de encerramento deste plano

Cada item W-01…W-28 tem um resultado objetivo registrado: implementado e
verificado com a evidência indicada, ou diferido explicitamente pelo owner com
o motivo. O plano fecha quando a issue da WebUI e as afirmações do tracker e do
guia refletirem o estado verificado — e não quando as tarefas apenas terminarem.

Evidência de execução é registrada no tracker Stage-2, com o SHA, os comandos,
os resultados e os limites, como nas seções E1–E27.

### 9.1 Estado em 2026-11-30

| Estado | Itens | Observação |
|---|---|---|
| Concluídos | W-25, W-26, W-28 | Correções de registro e referência cruzada; nenhuma altera código de runtime. |
| Movido | W-11 | Tarefa passa a morar no [guia do owner §1.4](02-2026-10-29-stage-2-owner-actions-guide.md); permanece listado aqui para a trilha. |
| Concluídos por decisão do owner | W-21, W-07 | **D-2** (default `log_content=False`) e **D-3** (colisão residual como erro JSON-RPC em HTTP 200) foram decididas em 2026-11-30 e registradas nos itens 27 e 28 do tracker §8.3. A implementação está no código e os gates locais passam. |
| Implementados, aguardando verificação remota | W-01, W-02, W-03, W-04, W-06, W-08, W-14, W-15, W-16, W-17, W-18 | O código existe no checkout, medido item a item, com `ruff check .` e `basedpyright` no baseline e a suíte Python igual ao HEAD limpo. Falta o gate remoto (Lote 3) e a evidência de W-05. Inventário e evidência: [tracker §8.14](closed/01-2026-10-27-stage-2-remediation-plan.md). |
| Implementados localmente nesta revisão | W-05, W-09, W-10, W-19, W-20, W-22 | Números de observação no tracker §8.14; o smoke F2 e o job recusam `PERCIVAL_DISPOSABLE_ENGINE29`; o harness I2 entra no filtro de broker; policy `0444`, `generatedAt` e a fixture `a011` têm teste. O gate remoto ainda depende do push (D-5). |
| Planejados | W-12, W-13, W-23, W-24, W-27 | W-12/W-13 dependem de D-4/D-5, W-27 depende de D-6, W-24 depende de D-7. W-23 continua o ensaio manual de A-012. |
| Bloqueados por decisão | D-1, D-4…D-8 | D-2 e D-3 saíram da lista; ver §6. |

A issue da WebUI **continua aberta**: W-01…W-04 estão implementados e os gates
locais passam, mas **W-05 não tem números** de latência e contagem de discoveries
registrados, então o critério de 20 s segue sem evidência.
