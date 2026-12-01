# Percival 02 — Isolamento do shell e da fila WebUI

**Estado:** proposto em 2026-11-30 · **Sequência:** 02 de 05 · **Base da análise:** `a78afed5`.

## Objetivo

Executar o shell selecionado sob a fronteira configurada e fazer cada mensagem WebUI rodar sob a autoridade conferida ao seu escopo. São duas correções independentes da v0.4.1. Priorizar o shell, depois a fila. Usar o procedimento de integração do plano 01. [Relatório, item 2](../reports/2026-11-30-nanobot-upstream-release-review.md#2-isolamento-do-shell-e-da-fila-webui) · [Plano 01](01-2026-11-30-upstream-tls-network.md#integração).

## Mudanças e execução

- [ ] **02.1 — Shell no sandbox.** Revisar `_prepare_command`, `_spawn` e `wrap_command` no caminho POSIX. O Percival resolve o shell selecionado depois de envolver o comando. Adaptar a composição para que o lançador do sandbox seja o processo externo e o shell selecionado execute dentro dele. Preservar a política de workspace e binds, o diretório efetivo, os caminhos com lista de argumentos e os parâmetros de ambiente, login e timeout aplicáveis a cada modo. Conferir também quem gerencia cancelamento e subprocessos. [Shell](../../nanobot/agent/tools/shell.py) · [Sandbox](../../nanobot/agent/tools/sandbox.py) · [Upstream `4dd3fbecb`](https://github.com/HKUDS/nanobot/commit/4dd3fbecb68d714f8c12b1bba7f459c32eadb930).
- [ ] **02.2 — Autoridade na fila WebUI.** Rastrear a autorização desde `inbound_commands.py` e o controlador de workspace até `_drain_pending`. Resolver e comparar o escopo efetivo de cada mensagem com o escopo do turno e das ferramentas ativas. Se divergir, interromper o prefixo injetável e manter essa entrada e o restante na fila, em ordem, para o worker executar sob o escopo aplicável. Revalidar no caminho que inicia o turno próprio. Preservar a distinção entre seleção de projeto e acesso pleno, aplicando o verificador e o teto de conexões restritas do Percival. [Entrada WebUI](../../nanobot/webui/inbound_commands.py) · [Autoridade de workspace](../../nanobot/webui/workspaces.py) · [Loop](../../nanobot/agent/loop.py) · [Upstream `219dd13fd`](https://github.com/HKUDS/nanobot/commit/219dd13fd87ef83397834ac340911165aa2934df).

## Aceite e verificação

| Parte | Evidência exigida para integração |
| --- | --- |
| Shell | No Linux com o sandbox ativo, um comando inofensivo pelo shell padrão e pelo shell explicitamente selecionado roda no diretório e sob as permissões esperadas. Conferir binds somente leitura ou graváveis, a recusa de acesso fora das raízes autorizadas e os caminhos de argv, shell e timeout que o diff afetar. [Testes do sandbox](../../tests/tools/test_sandbox.py) · [Testes de plataforma](../../tests/tools/test_exec_platform.py) |
| Fila | Em uma sessão com turno ativo, entradas de mesmo escopo elegíveis são injetadas em ordem. Uma entrada com escopo diferente fica no início do prefixo pendente e roda com as permissões do próprio turno. Depois dela, as mensagens seguintes continuam em ordem. Uma conexão restrita permanece dentro das capacidades concedidas ao enviar, alterar escopo e retomar a sessão. Conferir cancelamento e persistência das entradas no caminho coberto pelo diff. [Testes de inbox](../../tests/agent/test_session_inbox_controls.py) · [Escopos](../../tests/agent/test_workspace_scope.py) · [WebSocket](../../nanobot/channels/websocket/tests) |

Rodar os checks Python afetados e usar um sandbox Linux descartável para comprovar a execução atrás do lançador. Um teste com mock cobre a composição do comando e a ordem dos argumentos. Registrar separadamente o resultado da execução real. Se o contrato de eventos mudar, rodar também os checks dos clientes afetados e documentar a compatibilidade. [Política local de segurança](../../.agent/security.md) · [CI](../../.github/workflows/ci.yml).

## Saída

Integrar 02.1 e 02.2 em mudanças isoladas. Em caso de regressão, corrigir ou reverter a unidade afetada e revalidar sua fronteira. O plano 03 deve usar o comportamento de fila validado em 02.2 como referência para o indicador de início e a atribuição ao turno correto. A correção de shell é independente desse fluxo. [Próximo plano, continuidade de turnos e compactação](03-2026-11-30-upstream-turn-continuity.md).
