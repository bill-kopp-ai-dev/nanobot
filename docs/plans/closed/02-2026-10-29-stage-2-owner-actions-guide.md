# Stage-2 Percival — guia do owner

**Data / revisão:** 2026-11-30 / 2.3 — concluído. Fases 0–5 fechadas ou adiadas por decisão.
**Para:** Bill Kopp, owner do Percival.
**Papel:** só ações que exigem conta, organização, política ou decisão do owner.
O registro das decisões e a evidência ficam no
[tracker Stage-2](01-2026-10-27-stage-2-remediation-plan.md) §8.3.
A execução técnica fica no
[plano de remediação](03-2026-11-30-audit-remediation-plan.md), concluído em 2026-11-30.

Este guia não autoriza publicação, deploy, operação em dados reais nem mutação
de runtime. Não compartilhe senhas, tokens, chaves ou arquivos de credencial.

## O que a revisão de 2026-11-30 corrigiu

A revisão 2.0 misturava decisões já tomadas com uma lista que ainda as tratava
como pendentes, e descrevia um worktree que não existe mais. Medido neste
checkout e na API de Actions:

| Afirmação da revisão 2.0 | Estado medido |
|---|---|
| Seis commits locais nunca enviados (`c60fe27c`…`25fc908b`) e 24 arquivos sujos | `HEAD` = `origin/main` = `5db45eb96202fde371cd2a8c2e678a60e2e69daf`. A árvore de produto está limpa. |
| D-1 e D-4…D-8 ainda por responder | Registradas no tracker, itens 29–34. D-4 e D-8 foram adiadas até uma versão mais madura do agente. |
| O job de smoke continua vermelho por HTTP 409 de colisão | O 409 de colisão foi medido no SHA `2e7d7f74`. No código atual, colisão residual responde HTTP 200 com erro JSON-RPC `-32000` (`broker.py`, decisão D-3). Esse SHA **nunca rodou** no Actions. |
| Nenhum teste Percival consome a fixture A-011 | Existe `tests/mcp_docker/test_a011_consumer.py`. |
| Cron citado como `ci.yml:6` | O cron válido está em `.github/workflows/ci.yml` linhas 5–6: `23 3 * * *`. A matriz Python 3.12 / 3.14 e o job `MCP Docker broker smoke (Engine 27.5.1)` continuam no workflow. |
| Agenda parada e o resto do Actions saudável | O workflow `Test Suite` está `active`, e **não há nenhum run** — de agenda, push ou manual — depois de `2026-11-11T11:12:04Z` (`43009954018`, SHA `2e7d7f74`). Pushes de código posteriores, inclusive mudança em `ci.yml`, também não criaram run. |

A reconciliação de 2026-10-30 (runs #52, #64, #65, #67) permanece histórica.

## Como executar

Uma fase de cada vez, de cima para baixo. Não reabra uma fase marcada.
As fases 0–5 estão fechadas ou adiadas. A Fase 4 vinculou o SHA `bf9c252…`.

## Fase 0 — Campanha anterior, já executada

- [x] CI remoto reconciliado em 2026-10-30. Esse aceite não descreve o gate de hoje.
- [x] Teste autenticado do manager registrado no tracker (§8.9, §8.10, E27).
- [x] C01 e C03 aprovados em conteúdo em 2026-10-29, commit IaC `bf9c25201453f1f9c89b9a49030def4b2a053599`.
- [x] C02 em ADR `2026-10-29-iac-c02-percival-executor-transport.md`, revision `0.2-approved`.
- [x] A-011 presente na IaC (`scripts/preflight.py`, `scripts/bundle.py`, `bootstrap/install.sh`, testes). Instalação em host real continua fora deste guia.
- [x] Índice em `/home/bill/Projects/pblabs-mcp-index`, remote `bill-kopp-ai-dev/pblabs-mcp-index`.

Decisões de contrato que não se reabrem: R-10 (default do broker com exclusões),
`server.json` com `pblabs.app.yaml`, destino `pblabs-mcp-index`, Docker MCP
Catalog fora, cancelamento e deadline por transporte. Itens 8, 10, 12, 19 e 26
do tracker §8.3 e R-10 em §8.5.

## Fase 1 — Decisões do owner, já registradas

Fonte única: tracker §8.3, itens 27–34. Não repetir a pergunta.

- [x] **D-2** — default de `SessionPolicy.log_content` é `False` (`nanobot/session/manager.py`). Fecha W-21.
- [x] **D-3** — colisão residual é erro JSON-RPC em HTTP 200, não HTTP 409. Fecha W-07.
- [x] **D-1** — não recriar a frota MCP. Containers com `HostConfig.Memory = 0` permanecem assim. `restart` e `update-image` aplicariam o teto; não usá-los nesta campanha.
- [x] **D-5** — o código local já está em `origin/main` (`5db45eb9`). Não há push pendente deste guia. O gate remoto ainda não cobriu esse SHA, porque o Actions não criou run.
- [x] **D-6** — teto do compose de deploy da IaC, quando esse compose for escrito: 2048 MiB normais e 2560 MiB de pico. Não altera o compose Percival em execução e não autoriza recriar a frota.
- [x] **D-7** — AgentMail promovido a `manifest-approved`, com os alvos de secret já existentes. `manifest-approved` não é aprovação de release nem de pull. A declaração no pacote OCI continua dependendo de `server.json`, que o índice ainda não tem.
- [x] **D-4** — não há lista de exceções, e isso não é um problema agora. Severidade do Trivy e exceções só quando o agente estiver mais maduro. Fecha o caminho de W-12 nesta campanha. Tracker §8.3 item 30.
- [x] **D-8** — a parada do Actions fica para a mesma versão mais madura. Sem investigação de cota nem `workflow_dispatch` agora. Fecha o caminho de W-11 nesta campanha. Tracker §8.3 item 34.

## Fase 2 — Actions parado (W-11, D-8) — adiada

- [x] Decisão registrada: não investigar cota, faturamento, política nem disparar workflow enquanto o agente ainda for ser modificado de forma considerável.
- [x] O fato já medido fica de pé: workflow `active`, cron `23 3 * * *`, último run `43009954018` em 2026-11-11 no SHA `2e7d7f74`, e nenhum run de push posterior.

## Fase 3 — Run no SHA de `main` — adiada com D-8

- [x] `workflow_dispatch` em `5db45eb9` não faz parte desta campanha. O SHA antigo não é aceite do SHA atual.

## Fase 4 — Vincular o SHA dos contratos aos consumidores

O conteúdo de C01/C03 está aprovado e commitado na IaC em
`bf9c25201453f1f9c89b9a49030def4b2a053599`. A aprovação não implementa schema,
não adota deployment e não autoriza publicação.

- [x] Apontar esse SHA imutável a partir do Percival e de cada consumidor que declara depender de C01/C03.
- [x] Preservar o texto aprovado. Mudança posterior de conteúdo exige revisão nova.
- [x] Deixar testes de capabilities e CI autenticado para o plano 03. Esta fase só vincula o SHA.

**Aceite da fase:** a lista abaixo cita `bf9c25201453f1f9c89b9a49030def4b2a053599`. C02 continua no ADR local da IaC; o workspace IaC não tem repositório GitHub até a migração posterior.

| Consumidor | Onde cita o SHA |
|---|---|
| Percival | `docs/agent-runtime-contract.md` |
| Índice MCP (`pblabs-mcp-index`) | `docs/schema-0.2-proposal.md` |
| IaC (fonte aprovada, não consumidor) | `docs/agent-runtime-contract.md` e `docs/mcp-app-contract.md` já registravam o mesmo commit |

A fase em curso passou a ser nenhuma: as fases 0–5 estão fechadas ou adiadas.

## Fase 5 — Trivy (D-4, W-12) — adiada

- [x] Não há lista de exceções. A severidade que falha o build e qualquer exceção versionada esperam uma versão mais madura do agente.
- [x] W-12 não começa nos planos 02 e 03. A CI continua só com SBOM.

## Fora deste guia

- Publicar imagem, wheel, pacote ou código-fonte.
- Deploy, cutover, piloto ou mudança de pins no runtime.
- Recriar a frota MCP (D-1 já recusou).
- Investigar ou restaurar o Actions, e escolher severidade ou exceções do Trivy, antes de uma versão mais madura do agente (D-8 e D-4).
- Repetir o teste manual do manager. A anomalia de audit (dois `committed` para um `started`) fica no plano 03.
- Entregar token de Docker Hub ou segredo do manager no chat.
- Restaurar trackers legados.
- Reabrir R-10, schema, destino de metadata ou cancelamento/deadline.

## Retorno quando a fase aberta fechar

```text
Fase 4: consumidores=Percival docs/agent-runtime-contract.md, pblabs-mcp-index docs/schema-0.2-proposal.md; fonte=IaC bf9c25201453f1f9c89b9a49030def4b2a053599
```

Não inclua tokens, credenciais ou valores de secrets.
