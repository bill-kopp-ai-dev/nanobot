# Percival 02 — Isolamento do shell e da fila WebUI

**Revisão 2 · Proposto · Sequência 02 de 05.** Base Percival `d30bc50b`. As duas correções vieram na v0.4.1 e têm verificação independente. O indicador de fila do plano 03 depende da autoridade por entrada verificada aqui. [Relatório, item 2](../reports/2026-11-30-nanobot-upstream-release-review.md#2-isolamento-do-shell-e-da-fila-webui) · [Preparação comum](01-2026-11-30-upstream-tls-network.md#fase-0--preparar-a-execução-e-o-registro).

> **Comentário de execução.** Aplicar as atualizações diretamente no `main` privado do Percival, conforme a decisão de Bill Kopp para esta campanha pré-lançamento. Bill é a única pessoa trabalhando no projeto. [Exceção em B11](../percival-governance.md#b11-selective-upstream-intake).

## Diagnóstico e decisões de escopo

- Em `ExecTool`, `_prepare_command` envolve o comando com `wrap_command` e resolve o shell depois. Uma string pode chegar a `_spawn` com um shell externo ao lançador. O mesmo preparo atende `exec_session`, com ciclo de vida próprio. O trabalho adapta a posição do shell e preserva a política de binds. A revisão de capacidade de sessões (`9d979f422`, pós-v0.4.2) é independente e fica adiada. [Shell](../../nanobot/agent/tools/shell.py) · [Sandbox](../../nanobot/agent/tools/sandbox.py) · [Upstream `4dd3fbecb`](https://github.com/HKUDS/nanobot/commit/4dd3fbecb68d714f8c12b1bba7f459c32eadb930) · [Capacidade `9d979f422`](https://github.com/HKUDS/nanobot/commit/9d979f4224689c982299e1de172e7cb5991eb37b).
- O gateway já distingue `can_change_project` de `can_use_full_access` e recusa alteração explícita em chat ativo. O ponto a adaptar é a fronteira entre a autorização no ingresso e a injeção no turno ativo. `_drain_pending` resolve o escopo do contexto da entrada, enquanto a execução usa as ferramentas efetivas do turno em andamento. Cobrir esse caminho com entradas válidas pela admissão local e verificar separadamente o teto autorizado pelo verificador Percival. [Workspace WebUI](../../nanobot/webui/workspaces.py) · [Verificador e capacidades](../../nanobot/webui/ws_http.py) · [Loop](../../nanobot/agent/loop.py) · [Upstream `219dd13fd`](https://github.com/HKUDS/nanobot/commit/219dd13fd87ef83397834ac340911165aa2934df).

## Fase 0 — Mapear as fronteiras locais

- [ ] Para shell, levantar caminhos de string, argv, execução em sessão, shell/login, `cwd`, `PATH`, `HOME`, timeout e árvore de processos. Confirmar os modos selecionáveis no runtime atual e o perfil Linux com `bwrap` usado no ensaio.
- [ ] Para fila, traçar conexão e autorização em `inbound_commands.py`, escopo transitório e persistido, `WorkspaceScopeResolver.for_turn`, admissão no inbox, snapshot de pendências e construção de ferramentas no início do turno. Mapear a transição de mensagem injetável para turno próprio sem mudar a semântica de comandos e automações. [Comandos WebUI](../../nanobot/webui/inbound_commands.py) · [Resolução de workspace](../../nanobot/security/workspace_access.py) · [Enfileiramento no loop](../../nanobot/agent/loop.py#L1450).
- [ ] Selecionar fixtures que distingam dois projetos ou dois modos de acesso. Mapear a janela entre a autorização da mensagem e sua entrega ao inbox, onde a preparação de menções pode ceder ao loop. Usar uma sequência de admissão autorizada para testar a fronteira do gateway e testar o FIFO diretamente no inbox com escopos já admitidos. Registrar o comportamento anterior com arquivos descartáveis e ferramentas de fixture.

## Fase 1 — Executar o shell selecionado dentro do sandbox

- [ ] Validar o shell escolhido no preparo e montar o lançador como processo externo nos backends POSIX aplicáveis. Colocar o shell e seus argumentos de execução dentro do isolamento. Preservar o comando em argv como argumentos e evitar reinterpretar seus conteúdos como sintaxe em uma etapa externa.
- [ ] Manter `cwd` efetivo, binds de leitura e gravação, ambiente e flags de login conforme os contratos atuais. Garantir erro explícito se o lançador configurado falhar. Verificar as rotas sem sandbox e as adaptações de sintaxe existentes de outros backends sem atribuir qualificação de plataforma.
- [ ] Reusar os testes de composição, plataforma e processo. No Linux descartável com `bwrap` disponível, ensaiar comando inofensivo pelo shell padrão e pelo selecionado, diretório de trabalho, binds de leitura e escrita, recusa fora das raízes permitidas e timeout ou cancelamento. Conferir `exec_session` quando o preparo é compartilhado. [Sandbox](../../tests/tools/test_sandbox.py) · [Plataforma](../../tests/tools/test_exec_platform.py) · [Sessões de execução](../../tests/tools/test_exec_session_tools.py) · [Processos filhos](../../tests/tools/test_shell_reap.py).

**Saída da fase.** O lançador é o processo externo no modo isolado, o cenário Linux demonstra o limite de acesso e a execução normal e em sessão mantém seu ciclo de vida. Registrar mock e ensaio real como evidências distintas.

## Fase 2 — Preservar a autoridade de cada entrada na fila

- [ ] Comparar o escopo efetivo e normalizado da entrada com o escopo que originou as ferramentas do turno ativo. Fazer a comparação antes de construir o contexto dependente do escopo. Conservar a decisão de autorização do gateway e o tratamento de escopo de rascunho, escopo persistido e sessão já existente.
- [ ] Tratar uma entrada elegível de escopo divergente como barreira do prefixo. Manter essa entrada e as sucessoras no FIFO, inclusive diante de chegada concorrente, cancelamento durante conversão ou falha antes de consumir o prefixo. No worker, resolver o turno próprio e obter as ferramentas sob suas permissões. Preservar a semântica de comandos, follow-ups internos e entradas independentes já tratadas pelo loop.
- [ ] Exercitar no inbox uma sequência A/A/B/A com turno A ativo, onde identidade do projeto e acesso são observáveis por ferramentas de fixture. Confirmar injeção do prefixo elegível, processamento posterior de B sob B e preservação da ordem das mensagens seguintes. Cobrir recuperação ou cancelamento no ponto em que o adaptador muda a fila.
- [ ] Conferir mensagens e mutações de escopo em conexão local e conexão restrita, incluindo sessão já configurada e pedido em chat ativo. Verificar o teto de projeto/acesso concedido e os códigos de rejeição existentes. Dar ao plano 03 uma interação verificada para o vínculo entre confirmação, fila e turno efetivo. [Testes de inbox](../../tests/agent/test_session_inbox_controls.py) · [Testes de entradas](../../tests/agent/test_session_inputs.py) · [Workspaces](../../tests/utils/test_webui_workspaces.py) · [WebSocket](../../nanobot/channels/websocket/tests).

**Saída da fase.** Uma mensagem aceita somente recebe contexto e ferramentas sob autoridade compatível. A fila preserva a ordem e os consumidores mantêm a semântica das confirmações.

## Fase 3 — Verificar e fechar o lote

- [ ] Rodar as suítes focadas de shell, workspace, inbox e WebSocket e os checks Python comuns. Se o diff tocar `ws_http.py`, conferir o smoke do broker selecionado pelo CI. Se alterar contrato de evento, documentar a forma nova e rodar os checks dos clientes afetados. [CI](../../.github/workflows/ci.yml).
- [ ] Registrar os dois commits ou resultados separados e seus cenários de aceite. Para regressão, corrigir ou reverter a unidade afetada e repetir sua verificação de fronteira e os cenários dependentes já integrados.

[Próximo plano, continuidade de turnos e compactação](03-2026-11-30-upstream-turn-continuity.md).
