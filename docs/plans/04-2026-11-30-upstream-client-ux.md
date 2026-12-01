# Percival 04 — Mensagens longas na WebUI e Mermaid no TUI

**Estado:** proposto em 2026-11-30 · **Sequência:** 04 de 05 · **Base da análise:** `a78afed5`.

## Objetivo

Melhorar a leitura de mensagens longas na WebUI e avaliar diagramas Mermaid no TUI. Começar pelo recolhimento de mensagens, que pode avançar com a API e o armazenamento atuais. Tratar Mermaid como adoção opcional com avaliação de dependências e do binário distribuível. Usar o procedimento de integração do plano 01. [Relatório, item 4](../reports/2026-11-30-nanobot-upstream-release-review.md#4-recursos-de-interface-que-podem-avançar-sem-migração) · [Plano 01](01-2026-11-30-upstream-tls-network.md#integração).

## Mudanças e execução

- [ ] **04.1 — Recolher mensagens longas na WebUI, v0.4.2.** Adaptar `MessageBubble`, os estilos e as traduções para medir a altura renderizada do texto e mostrar expandir/recolher quando passar do limite. Usar o limite upstream de metade da altura da área visível como referência e verificar a resposta ao redimensionamento. Reusar a ação que copia a mensagem completa e manter acessíveis anexos, citações, menções, navegação e controles de entrega. Revisar o diff com 03.2 caso ambos alterem o componente. [Componente local](../../webui/src/components/MessageBubble.tsx) · [Plano 03](03-2026-11-30-upstream-turn-continuity.md) · [Upstream `09384cab2`](https://github.com/HKUDS/nanobot/commit/09384cab26a91049caaf29856e6d89d8e116b1e5).
- [ ] **04.2 — Avaliar Mermaid no TUI, v0.4.0.** Prototipar na renderização do transcript com os mecanismos existentes de atualização e encerramento da interface. Comparar o worker e a rasterização nativa do patch upstream com o build Bun e o empacotamento do Percival. Inventariar as dependências novas, licenças e avisos exigidos. Renderizar localmente sem rede e manter o bloco como texto quando o terminal não suportar imagem ou a renderização falhar. Verificar que geração de imagens e saída incompleta durante streaming não prejudiquem a navegação nem o encerramento. Só integrar após o aceite técnico e de empacotamento. [Transcript TUI](../../tui/src/rendering/transcript.ts) · [Scripts do TUI](../../tui/scripts) · [Avisos de terceiros](../../THIRD_PARTY_NOTICES.md) · [Upstream `9adbcc2ce`](https://github.com/HKUDS/nanobot/commit/9adbcc2cef16404334f65f56550ca1404299306a).

## Aceite e verificação

| Parte | Evidência exigida para integração |
| --- | --- |
| WebUI | Mensagens curtas seguem visíveis. Em telas estreitas e largas, a mensagem longa expande e recolhe por teclado e ponteiro, mantém foco e expõe seu estado ao leitor de tela. Copiar entrega o texto completo em ambos os estados. Conferir anexos, redimensionamento e navegação no histórico. Rodar teste de componente, verificação de layout em navegador e `bun run lint`, `bun run test:coverage` e `bun run build` na WebUI. [Testes do componente](../../webui/src/tests/message-bubble.test.tsx) · [Scripts WebUI](../../webui/package.json) |
| TUI | Um diagrama válido é renderizado offline no binário empacotado para Linux `amd64`. Um diagrama inválido ou terminal sem imagens preserva o texto. Verificar redimensionamento, transcript longo, renderização durante streaming e saída limpa. Rodar `bun run check`, `bun run test` e `bun run build` no TUI, verificar empacotamento e smoke dos alvos afetados no workflow vigente e registrar os avisos de licença do artefato. [Testes de transcript](../../tui/src/app/transcript.test.ts) · [Scripts TUI](../../tui/package.json) · [Workflow de empacotamento](../../.github/workflows/tui-release.yml) |

## Saída

Integrar WebUI e TUI em mudanças próprias. Se Mermaid falhar nos critérios, registrar a decisão e a evidência de adiamento. O candidato SQLite pode ser avaliado independentemente dessa decisão. [Próximo plano, avaliação da migração SQLite](05-2026-11-30-upstream-sqlite-migration.md).
