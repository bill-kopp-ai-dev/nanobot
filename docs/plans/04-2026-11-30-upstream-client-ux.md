# Percival 04 — Mensagens longas na WebUI e Mermaid no TUI

**Revisão 2 · Proposto · Sequência 04 de 05.** Base Percival `d30bc50b`. Entregar primeiro a melhoria WebUI e depois decidir sobre Mermaid. Ambas funcionam com o protocolo e o armazenamento atuais. [Relatório, item 4](../reports/2026-11-30-nanobot-upstream-release-review.md#4-recursos-de-interface-que-podem-avançar-sem-migração) · [Preparação comum](01-2026-11-30-upstream-tls-network.md#fase-0--preparar-a-execução-e-o-registro).

> **Comentário de execução.** Aplicar as atualizações diretamente no `main` privado do Percival, conforme a decisão de Bill Kopp para esta campanha pré-lançamento. Bill é a única pessoa trabalhando no projeto. [Exceção em B11](../percival-governance.md#b11-selective-upstream-intake).

## Fase 0 — Verificar as superfícies locais e upstream

- [ ] Em `MessageBubble`, mapear texto do usuário, citações, anexos, menções, status de entrega, cópia e o ramo `IncomingSessionMessage`. Ele usa Markdown para entradas de outra sessão. O upstream passou a recolher esse ramo após a v0.4.2. Usar a correção como complemento da mesma feature, mantendo a apresentação e a navegação locais. [Componente Percival](../../webui/src/components/MessageBubble.tsx) · [v0.4.2 · `09384cab2`](https://github.com/HKUDS/nanobot/commit/09384cab26a91049caaf29856e6d89d8e116b1e5) · [Pós-v0.4.2 · `dc1faf3b7`](https://github.com/HKUDS/nanobot/commit/dc1faf3b775c7b99e4e4e230c4257b4f083fe41a).
- [ ] Traçar `Transcript` e a criação e atualização de Markdown no TUI. Revisar o upstream do Mermaid em partes, incluindo parser `pele`, rasterização nativa via `@resvg/resvg-js`, worker, validação de SVG, capacidade do terminal e scripts de empacotamento. Inventariar dependências já presentes no Percival e novas dependências com o custo de manter cada uma. [Transcript](../../tui/src/rendering/transcript.ts) · [v0.4.0 · `9adbcc2ce`](https://github.com/HKUDS/nanobot/commit/9adbcc2cef16404334f65f56550ca1404299306a) · [Manifesto upstream na revisão](https://github.com/HKUDS/nanobot/blob/9adbcc2cef16404334f65f56550ca1404299306a/tui/package.json).

## Fase 1 — Implementar o recolhimento na WebUI

- [ ] Medir a altura do corpo de texto renderizado. Usar metade da altura visível como limiar inicial, conforme upstream. Reavaliar ao redimensionar a janela e quando o conteúdo alterar o layout. Manter expandido o item aberto pelo usuário enquanto fizer sentido para a mesma mensagem e reinicializar ao mudar a identidade. Evitar realimentação entre a altura comprimida e a medição da altura natural.
- [ ] Reusar expandir/recolher e o tratamento de foco em texto de usuário e Markdown de outra sessão. Manter `aria-expanded`, nome de controle traduzido e navegação por teclado. Conservar seleção e cópia do texto completo, assinaturas da sessão, anexos e ações existentes em desktop e mobile. Priorizar o corpo de texto para a medição e preservar a interação com conteúdo que fique oculto visualmente.
- [ ] Reaplicar o trecho sobre o componente vigente após alterações do indicador 03.2, se integrado, e conferir estados de envio, processamento, erro e mensagens temporárias. Manter as interfaces de eventos, armazenamento e cópia já usadas pelo componente. [Plano 03](03-2026-11-30-upstream-turn-continuity.md) · [Mensagens locais](../../webui/src/components/MessageBubble.tsx).

## Fase 2 — Verificar e integrar a WebUI

- [ ] Estender o teste de componente para mensagem curta, longa e de outra sessão, incluindo texto copiado e controles. Verificar em navegador a altura real, mudança de viewport, foco, teclado, texto sem quebra, mensagem com anexo e navegação de histórico. Registrar a verificação de layout separadamente das medições simuladas no teste de componente. [Testes](../../webui/src/tests/message-bubble.test.tsx).
- [ ] Rodar `bun run lint`, `bun run test:coverage` e `bun run build` no diretório `webui`. Conferir traduções `pt-BR` e `en` e o fallback para as demais. Conferir a seleção do build de imagem para mudanças em `webui/`. Registrar o commit dessa feature separadamente do TUI. [Scripts WebUI](../../webui/package.json) · [CI](../../.github/workflows/ci.yml).

**Saída da fase.** A mensagem curta continua aberta. Mensagens longas das duas origens recolhem, expandem e copiam integralmente, com controle acessível e anexos e navegação funcionais.

## Fase 3 — Prototipar Mermaid com o ciclo de vida do TUI

- [ ] Implementar a prova de conceito no ponto de extensão do Markdown, usando como base o fluxo de transcript e o teardown local. Manter o bloco textual disponível nos terminais sem suporte, em diagramas inválidos e enquanto a renderização não tiver resultado. Evitar renderizar cercas incompletas em streaming e liberar workers, cache, imagens e filas ao trocar de transcript ou encerrar.
- [ ] Preservar a execução offline. Revisar o tratamento upstream de conteúdo gerado, recursos SVG locais e limites de entrada, rasterização e concorrência. Usar fixtures de fluxo básico, texto Unicode, bloco inválido, atualização e dimensões acima do limite. Confirmar fallback textual e que rolagem e teclado seguem responsivos.
- [ ] Verificar a resolução do módulo nativo no build compilado, o worker incluído no artefato e o carregamento em instalação limpa. Inspecionar as licenças diretas, transitivas e nativas, os avisos do pacote e eventuais obrigações de redistribuição. Atualizar o bundle de avisos somente se a mudança avançar. [Build e empacotamento](../../tui/scripts) · [Avisos locais](../../THIRD_PARTY_NOTICES.md).

## Fase 4 — Decidir e verificar o candidato TUI

- [ ] Rodar `bun run check`, `bun run test` e `bun run build` no TUI. Exercitar o binário empacotado `linux-x64` em Linux `amd64`, offline, em terminal com imagens e em terminal de fallback. Conferir redimensionamento, atualização do transcript, rolagem e saída limpa. Usar `scripts/pty_smoke.py` para as verificações de CLI que ele cobre. [Scripts TUI](../../tui/package.json) · [Smoke PTY](../../tui/scripts/pty_smoke.py) · [Testes do transcript](../../tui/src/app/transcript.test.ts).
- [ ] Conferir os alvos de TUI afetados. O workflow de TUI inclui `linux-x64` e `linux-arm64`, enquanto o alvo inicial da imagem OCI é `linux/amd64`. Registrar evidência por artefato e arquitetura, inclusive cross-build ou teste nativo conforme o alvo. [Workflow TUI](../../.github/workflows/tui-release.yml) · [Contrato de runtime](../agent-runtime-contract.md).
- [ ] Registrar adoção ou adiamento com custo de dependências, cobertura de terminal, resultados do pacote e licença. Integrar o TUI somente se houver fallback adequado e o binário distribuível passar nas verificações. Se a feature regredir, reverter junto com dependências, build e avisos do mesmo lote.

[Próximo plano, avaliação da migração SQLite](05-2026-11-30-upstream-sqlite-migration.md).
