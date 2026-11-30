# WebUI não consegue carregar o status dos servidores MCP Docker

- **Status:** aberta. O plano de remediação da auditoria está concluído e em `docs/plans/closed/`. W-01…W-05 estão implementados e a medição de W-05 está no tracker. D-8 adiou o gate remoto até uma versão mais madura do agente. A issue continua aberta pelos critérios de resolução da WebUI, sem esperar esse gate agora.
- **Reportado em:** 2026-11-01
- **Severidade proposta:** média — falha a observabilidade/gestão visual, sem evidência de que os MCPs tenham parado
- **Área:** WebUI, rota de snapshot MCP Docker e observação do broker
- **Correção:** [plano de remediação da auditoria](../plans/closed/03-2026-11-30-audit-remediation-plan.md) Lote 1 (W-01…W-05), concluído em 2026-11-30; causa em [auditoria §3.2](../audits/2026-11-30-issues-and-plans-audit.md); estado medido em [tracker §8.14](../plans/closed/01-2026-10-27-stage-2-remediation-plan.md)

## Sintoma

Na página `http://127.0.0.1:8765/#/mcp-containers`, a WebUI mostra o alerta:

> Could not load Docker MCP status. Try again.

A captura do operador mostra a página sem os cards de servidores. Em capturas
anteriores do mesmo episódio, os cards apareciam com `Data outdated; refresh
failed`, embora Docker e MCP estivessem indicados como `running`/`connected`.
O usuário reportou que o erro persiste após atualização das imagens do gateway,
broker e Deep Research.

## Estado observado

Inventário read-only posterior confirmou os containers ativos:

- Gateway: `sha256:d96a060e2c24b53a5765323ae4df142d89a2823e47ca23b3d764af92054fb9fa`,
  revisão `093da161b443c7cf756cf13f29633967baf62c09`, status `running/healthy`.
- Broker: `sha256:eb5ce9ef51ed9117fc0b2efe262dc8acbbd85eeff03ff3ff7bef6f437783bb81`,
  mesma revisão, status `running/healthy`.
- Deep Research: `sha256:1863c62b1f4a7420c191e315dd1a9fad1d4c9b4de0c762490aa369ee30585196`,
  confirmado tanto na referência configurada quanto no container.

Esses sinais não provam que a leitura autenticada do snapshot esteja saudável;
health do gateway/broker e conectividade MCP são checks distintos da rota WebUI.

### Atualização — captura posterior da WebUI (2026-11-01)

Em captura fornecida pelo operador após a limpeza de imagens, a página
`#/mcp-containers` carregou a lista de seis servidores Percival. Os seis cards
mostram Docker `running` e MCP `connected`: AgentMail, Weather, OSM, Deep
Research, Notes e Khan Calendar. AgentMail está selecionado; o detalhe mostra
gateway intent `running`, `Enabled in gateway: yes`, 24 tools observadas e o
image ID completo `sha256:ccf56dbe83f91efb1411f381b5de17d4a9673721b58584212d52f74deb87196c`.
Os demais image IDs aparecem truncados na captura.

Esta captura é evidência de que a página carregou e apresentou um snapshot
conectado naquele momento. Ela não identifica a causa do erro anterior, não
correlaciona um request HTTP específico nem demonstra que o comportamento
permaneça estável em polling/retry. A issue continua aberta até a causa ou uma
regressão reproduzível ser esclarecida e os critérios de resolução serem
verificados.

Captura anterior de logs do gateway mostrou três respostas `200` à rota
`/api/settings/mcp-docker/list`, com durações de `6583`, `5439` e `4997` ms.
Essas linhas indicam latência elevada, mas não explicam o alerta visual; não há
correlation IDs nem resposta/corpo HTTP dessas requisições no material
disponível. É necessário confirmar se as linhas pertencem ao mesmo refresh que
produziu o erro.

## Código relevante

- `webui/src/components/McpContainersPage.tsx`: `refresh()` chama
  `fetchMcpDockerSnapshot`; exceção não-401 resulta na mensagem genérica. A
  página faz polling a cada 30 s e expõe retry manual.
- `webui/src/lib/api.ts`: `fetchMcpDockerSnapshot()` lê
  `/api/settings/mcp-docker/list` usando `API_READ_TIMEOUT_MS = 20_000`.
- `nanobot/webui/settings_routes.py`: rota/backend que obtém a configuração e
  solicita as observações do broker.
- `nanobot/mcp_docker/broker.py`: observação do estado Docker/MCP e cache read-only
  de 10 s para compartilhar snapshots de chamadas sobrepostas.

O componente distingue 401 de outros erros. A mensagem observada, portanto,
classifica a falha apenas como não-401; ainda pode corresponder a timeout,
resposta 5xx, erro de parsing/transporte ou falha parcial no snapshot. Nenhuma
dessas causas está confirmada.

## Investigação necessária

A investigação passou a ser executada como item rastreável no
[plano de remediação da auditoria](../plans/closed/03-2026-11-30-audit-remediation-plan.md),
Lote 1. Esta issue guarda o defeito e os critérios; o plano guarda o trabalho.

| # | Passo | Item |
|---|---|---|
| 1 | Reproduzir com os image IDs acima e registrar, para o mesmo refresh, timestamp, duração, status HTTP, corpo sanitizado, erro do browser e correlation/request ID do gateway/broker. Não incluir bearer, tokens, env ou conteúdo de configuração sensível. | W-05 |
| 2 | Confirmar se falha a requisição inicial, o polling, o retry manual ou mais de uma requisição concorrente. Correlacionar Network/Console do browser com os logs do gateway e broker. | W-05, W-04 |
| 3 | Medir a rota autenticada sob chamadas simultâneas e comparar com o limite de leitura de 20 s. Verificar contenção entre observações, discovery MCP, inspeção Docker e serialização do snapshot. | W-01, W-05 |
| 4 | Distinguir falha total de observação parcial: estados guardados não devem ser apresentados como atuais quando a leitura falhou; ao mesmo tempo, um MCP conectado não deve desaparecer da UI por erro transitório sem diagnóstico suficiente. | W-01, W-03 |
| 5 | Corrigir a causa e adicionar regressões para a rota e para o comportamento da página em timeout/5xx/transporte, incluindo refresh manual e polling. | W-02, W-04 |

### Atualização — causa provável identificada (2026-11-30)

A auditoria de 2026-11-30 localizou no código um caminho de contenção que
produz exatamente o sintoma relatado — MCPs `running`/`connected`, gateway e
broker saudáveis e a página no alerta genérico. Detalhe em
[auditoria §3.2](../audits/2026-11-30-issues-and-plans-audit.md).

A cadeia: `_admit_mcp_request` (`broker.py:73-104`) serializa as chamadas MCP por
servidor e retém `server.lock` por até 150 s durante uma `tools/call`; a
observação do mesmo servidor adquire **o mesmo** lock (`broker.py:715`) sem
timeout de aquisição, e o cache de 10 s só é consultado **depois** de adquirir o
lock (`broker.py:715-720`), de modo que uma observação bloqueada nem consegue
servir o snapshot em cache; `DockerMcpService.list()` observa os servidores
**sequencialmente** (`service.py:108-125`); e o cliente WebUI aborta em 20 s
(`webui/src/lib/api.ts:54`), antes do cliente do broker (30 s,
`nanobot/mcp_docker/client.py:55`).

Isso é compatível com as respostas 200 de 4.997–6.583 ms registradas acima — o
caminho que não estoura — e com o alerta aparecer mesmo com tudo saudável.

**Ainda não há teste cobrindo "observação bloqueada atrás de uma `tools/call` em
voo"**: `test_wait_for_server_lock_is_inside_deadline`
(`tests/mcp_docker/test_broker_call_lifecycle.py:97`) cobre o lado da requisição,
não o lado da observação. A regressão correspondente é o item W-04.

### Atualização — implementação e gates (2026-11-30)

W-01…W-04 estão **implementados** no checkout, medidos item a item em
[tracker §8.14](../plans/closed/01-2026-10-27-stage-2-remediation-plan.md): a
observação serve o cache antes de adquirir `server.lock`, adquire o lock com
timeout de 10 s e devolve o snapshot em cache marcado como `observationStale` com
`observedAt`; a lista observa os servidores concorrentemente sob orçamento total
de 15 s; a rota isola a falha do manager com `{error:{reason,message}}` e status
503/502; e a WebUI classifica a falha em cinco classes preservando o último
snapshot bom, marcado como desatualizado.

Os gates locais passaram depois da correção do que falhava: `ruff check .`
verde, `basedpyright` no mesmo baseline do HEAD limpo (1350, zero novos), a suíte
Python em **4 failed, 7488 passed** — as mesmas 4 falhas ambientais do HEAD limpo
(`nanobot/web/dist/assets` é `root:root`) — e 26 testes WebUI em
`mcp-containers.test.tsx`.

**W-05 está registrado** no tracker §8.14: cache 10 s, lock por servidor 10 s,
lista 15 s (até 8 servidores em paralelo) e leitura do browser 20 s. Um snapshot
sem cache, com resources e prompts anunciados, faz 4 `docker attach`. A
discovery simulada desses 4 pedidos terminou em menos de 1 s, abaixo do
timeout de 20 s. A issue continua aberta pelos critérios de resolução da
WebUI. D-8 adiou o gate remoto, e ele não segura esta issue. O comportamento de
**D-3** — 409 residual como erro JSON-RPC em HTTP 200 — está decidido e
registrado no tracker §8.3.

## Critérios de resolução

- A rota autenticada responde com snapshot coerente e status/erro diagnóstico
  sanitizado; estados obsoletos são identificados explicitamente. → W-01, W-03
- Refresh inicial, polling e retry não deixam a página presa no alerta quando a
  API retorna com sucesso, e exibem estado de falha preciso quando não retorna.
  → W-02
- Chamadas concorrentes permanecem abaixo do timeout de 20 s no runtime de
  teste, com latência e quantidade de discoveries documentadas. → W-01, W-05
- Testes focados da rota e da WebUI passam; nenhuma alteração de pin/configuração
  dos MCPs é necessária para encobrir a falha. → W-04

A issue só é fechada quando **todos** os critérios estiverem verificados e
registrados no tracker Stage-2, com W-01…W-05 concluídos.

## Próxima ação

O [plano de remediação](../plans/closed/03-2026-11-30-audit-remediation-plan.md)
está concluído. W-01…W-05 estão implementados e a medição de W-05 está no
tracker. Esta issue continua aberta até os quatro critérios de resolução acima
serem verificados no comportamento da WebUI.

A pesquisa real de Deep Research continua como validação separada e não deve ser
repetida automaticamente por causa desta falha de UI.
