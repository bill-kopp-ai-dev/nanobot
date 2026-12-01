# Percival 05 — Avaliação da migração de histórico para SQLite

**Estado:** proposto em 2026-11-30 · **Sequência:** 05 de 05 · **Base da análise:** `a78afed5`.

## Objetivo

Demonstrar em candidato próprio se um armazenamento SQLite para o histórico do modelo e dos clientes melhora a consistência e a operação do Percival. O gestor local grava sessões em `JsonlSessionStore` e a WebUI mantém transcript e segmentos com manifesto. O upstream centraliza a persistência, importa JSONL e usa WAL e versão de schema. Usar o procedimento de integração do plano 01 e avaliar contra o `main` vigente, incorporando ao ensaio os contratos de fila, reconexão e recuperação efetivamente integrados em 02–03. [Relatório, item 5](../reports/2026-11-30-nanobot-upstream-release-review.md#5-sqlite-como-migração-separada) · [Plano 01](01-2026-11-30-upstream-tls-network.md#integração) · [Plano 03](03-2026-11-30-upstream-turn-continuity.md).

## Origem

O commit `8f6a5594f` introduz a camada SQLite em v0.4.0. `b32b1327c`, também em v0.4.0, unifica a persistência dos históricos do modelo e de exibição. Usar a implementação e o importador de v0.4.2 como referência de comparação. Isolar os mecanismos de armazenamento necessários e manter as interfaces dos consumidores do Percival durante o protótipo. [Centralização `8f6a5594f`](https://github.com/HKUDS/nanobot/commit/8f6a5594fbc0b79b0d9e3d8e82a864bdddf330b9) · [Histórico `b32b1327c`](https://github.com/HKUDS/nanobot/commit/b32b1327ceb0e7fb9ecbb3ad9f0e7bf04fccb8a6) · [Store de referência](https://github.com/HKUDS/nanobot/blob/v0.4.2/nanobot/session/sqlite_store.py).

## Mudanças e execução

- [ ] **05.1 — Inventariar registros e consumidores.** Mapear chaves de sessão e workspace, metadados e registros privados, checkpoints, JSONL atual e legado, transcript ativo e pares de segmentos e manifestos. Identificar onde cada registro é gravado e lido, incluindo a projeção WebUI, o TUI, a CLI e a API onde consumirem esse estado. Definir como preservar a ordem, IDs, paginação e as referências às mídias. Preparar fixtures representativas com registros antigos, segmentos e um turno interrompido. Medir latência de abertura e paginação, tempo de recuperação e espaço ocupado no baseline. [Session manager](../../nanobot/session/manager.py) · [Transcript](../../nanobot/webui/transcript.py) · [Recuperação](../../nanobot/session/recovery.py) · [Contrato de runtime](../agent-runtime-contract.md).
- [ ] **05.2 — Prototipar schema e importação.** Partir do contrato `SessionStore` e mapear os campos usados na projeção do transcript. Preservar identidade, autoridade de workspace e confidencialidade dos checkpoints. Especificar as transações necessárias para publicar estado consistente, a importação idempotente e como detectar e recuperar uma interrupção sem omitir ou duplicar registros. Preservar os originais na cópia de ensaio. Validar a versão do schema antes de escrever e tratar de forma explícita divergências no inventário de importação e formatos não suportados.
- [ ] **05.3 — Ensaiar migração e recuperação.** Usar cópias descartáveis com um único escritor de runtime. Testar leitura anterior, importação, retomada de turno, gravação de novas mensagens, reinício e segunda tentativa de importação. Verificar integridade, permissões, propriedade dos arquivos e restauração consistente com WAL. Demonstrar rollback com as entradas posteriores à migração, usando exportação ou recuperação testada para a versão anterior. Medir tempo e espaço para migração e rollback, além das mesmas operações do baseline. [Layout e escritores](../agent-runtime-contract.md) · [Runbook, verificação](../../RUNBOOK-sync-upstream.md#verificação-após-a-importação).
- [ ] **05.4 — Decidir adoção com a evidência do candidato.** Comparar paridade funcional, consistência demonstrada, desempenho, custo de migração e recuperação. Registrar integrar, replanejar ou adiar, com o SHA do candidato e a direção definida por Bill. Se a adoção avançar, acompanhar o candidato com instruções de backup, migração, verificação e retorno, documentando os formatos aceitos e a transição de estado. [Governança B11–B13](../percival-governance.md#b11-selective-upstream-intake).

## Aceite e verificação

| Dimensão | Evidência exigida para propor integração |
| --- | --- |
| Paridade | Inventário conciliado entre origem e destino por identidade e tipo de registro. Conferir sessões com escopo, ordenação em histórico paginado e segmentado, projeção dos clientes, arquivos antigos, novos registros após reinício e recuperação de checkpoints. [Testes de sessão](../../tests/session/test_session_store.py) · [Testes de transcript](../../tests/utils/test_webui_transcript.py) · [Projeção](../../tests/webui/test_session_projection.py) |
| Integridade e retorno | Importação repetida ou interrompida deixa uma única versão consistente. Backup e restauração preservam permissões e histórico, inclusive as novas mensagens e o estado de retomada coberto pelo ensaio. Conferir restauração com o runtime anterior sobre dados compatíveis. Um revert de imagem, por si só, deixa o banco e as novas escritas no formato migrado. [Testes de recuperação](../../tests/session/test_recovery.py) · [Contrato de runtime](../agent-runtime-contract.md) |
| Verificação de produto | Rodar os checks Python e os gates afetados de protocolo, clientes, KG, empacotamento e imagem. Registrar a medição comparativa e o resultado para o SHA ensaiado. Se a evidência de consistência, compatibilidade e rollback estiver incompleta, manter o candidato em avaliação. [CI](../../.github/workflows/ci.yml) · [Reúso de evidência](../../.agent/workflow.md) |

## Limite da campanha

O candidato é exercitado com fixtures e cópias de ensaio. Publicação de imagem e cutover em dados reais seguem a governança e as decisões de destino existentes. [Governança B13](../percival-governance.md#b13-release-authority) · [Stage-2, bloqueios de deploy](closed/01-2026-10-27-stage-2-remediation-plan.md).
