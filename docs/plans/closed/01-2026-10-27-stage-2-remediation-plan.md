# Stage-2 — Remediação do Percival (`nanobot`)

**Data / revisão:** 2026-11-30 / 2.5 — encerramento. Decisões D-1 e D-4…D-8
registradas na §8.3, itens 29–34. D-4 e D-8 foram retomadas no mesmo dia:
Trivy/exceções e a parada do Actions ficam para uma versão mais madura do agente.
**ID / estado:** S2-NB / concluído em 2026-11-30. Aceite local do que este plano
cobre; push, Trivy, agenda de CI, V-PILOT e recriação da frota ficam fora deste
encerramento, pelos itens 29–34.
**Posição na sequência de execução:** **01 de 03** — registro mestre. Comece por
aqui e mantenha aberto durante toda a execução: é onde ficam as decisões já
tomadas, o estado por ação e o destino da evidência.
**Checkout executor:** `/home/bill/Projects/nanobot`.
**Responsável:** Bill Kopp é o único owner, trabalhador, decisor e signatário do
Percival, das aplicações MCP relacionadas e da infraestrutura IaC da Positronic
Bean Labs; executor técnico: Positronic.
Contato: `bill.kopp.dev@gmail.com`; site `labs.positronicbean.com` (em desenvolvimento).

## 1. Objetivo, fontes e baseline

Corrigir ou tratar explicitamente todos os achados da **seção 6** do
[relatório Percival](../../../positronic-bean-IaC/docs/reports/2026-10-27-nanobot-iac-readiness-report.md#6-achados-issues-e-inconsistências),
complementado pelas seções 7 e 9. Origem: 12 achados e 12 ações, sendo 1 P0,
3 P1 e 8 P2. Snapshot diagnosticado: `766d33bfeca997e4159f2cf9561782c668f39b60`.
Na emissão deste plano o HEAD é `62d1e4e2`; não se presume que evidência do snapshot
anterior qualifique esse HEAD. Há exclusões documentais locais preexistentes.

[Plano coordenador stage-2](../../../positronic-bean-IaC/docs/plans/2026-10-27-iac-v1-stage-2-remediation-plan.md)
— atualizar S2-NB nas seções 3 e 7 ao finalizar. Referências comuns:
[consolidação](../../../positronic-bean-IaC/docs/reports/2026-10-26-stage-1-consolidated-readiness-report.md)
e [D-01..D-06](../../../positronic-bean-IaC/docs/decisions/2026-10-27-iac-stage-1-scope-and-pilot-decisions.md).

Este plano permanece o tracker local desta campanha. Não retoma deploy/VPS/cutover,
I3/B13 ou gates adiados. Os planos ativos L*/D* seguem localmente excluídos; o
mapeamento disponível no relatório/coordenador foi preservado sem recriar esses
arquivos. Decisão de Bill em 2026-10-29: trackers L*/D* antigos são obsoletos; seguir
somente os planos ativos vigentes. Referências legadas permanecem como proveniência,
não como trackers ativos. As ações técnicas sem encaminhamento permanecem abertas até
terem dependência e resultado rastreáveis; Bill continua owner único, sem exigir novo
owner ou aceite duplicado e sem recriar trackers.

### 1.1 Sequência de execução dos documentos de plano

O prefixo numérico no nome do arquivo indica a **posição na sequência de
execução**, não a ordem interna de cada documento. Os três documentos de plano
vivos são lidos e executados nesta ordem:

| # | Documento | Papel na execução | Quando |
|---|---|---|---|
| **01** | [tracker Stage-2](01-2026-10-27-stage-2-remediation-plan.md) | Registro mestre: o que já foi decidido, os critérios e onde a evidência é registrada. | **Concluído em 2026-11-30.** Permanece a referência das decisões. |
| **02** | [guia de ações do owner](02-2026-10-29-stage-2-owner-actions-guide.md) | Decisões do owner e vínculo do SHA C01/C03. D-4 e D-8 ficam para uma versão mais madura do agente. | **Concluído em 2026-11-30.** |
| **03** | [plano de remediação](03-2026-11-30-audit-remediation-plan.md) | Execução técnica: W-01…W-28. W-11 e W-12 ficam adiados. | **Concluído em 2026-11-30.** |

**Por que esta ordem.** O passo 02 precede o 03 em conteúdo, não em tempo: as
decisões D-1…D-8 destravam itens concretos do passo 03 (D-1→W-21/D-1, D-2→W-21,
D-4→W-12, D-5→W-13, D-6→W-27, D-7→W-24), e a única ação aberta do guia — W-11,
restaurar a agenda de CI — é pré-requisito para que a evidência remota do Lote 3
seja interpretável. O passo 01 vem antes porque é dele que se descobre o que já
foi decidido, para não reabrir decisão nem repetir evidência.

**Nenhum passo bloqueia o próximo.** O passo 02 não trava o 03: os itens que
não dependem de decisão (W-01…W-05, W-06…W-10, W-14…W-20, W-22, W-23) podem
começar assim que as decisões que os afetam forem tomadas, item a item.

## 2. Preparação obrigatória da execução

- [x] Ler `AGENTS.md`, `.agent/workflow.md`, runtime contract, runbook e handoff;
  reconciliar com bill os trackers L*/D* localmente excluídos. A leitura foi feita;
  Bill decidiu em 2026-10-29 que os trackers antigos são obsoletos e que somente os
  planos ativos vigentes serão usados. Arquivos ausentes não foram restaurados.
- [x] Registrar SHA/worktree e ambiente. Baseline de execução:
  HEAD `8c2ac64b68e8428dd1ed38e4474a7e4c91f26720`, worktree dirty preexistente;
  Python 3.12.14 em `nanobot-stage2-env`; Bill é owner e decisor único, Positronic
  executa o trabalho técnico. O caso 143 foi reproduzido antes da correção; alterações
  de produto/teste foram commitadas em `a51802103a1cfac26e394e469f757fff1072784b`.
- [x] Distinguir IaC **D-01..D-06** de Percival **D01..D12** e usar o mapeamento
  A-001→L06/D08, A-002→L02, A-006→L14/L15/D03 e as dependências das ações abaixo.
- [x] Decisão `R-02` (2026-10-28): registro histórico da receita restrita e da
  proposta `mounts=[]` por default. Em 2026-10-29, Bill supersedeu formalmente
  R-02 quanto ao default de mounts por `R-10`: manter o acesso amplo como default,
  conforme B14/B22/B23–B25; ver seção 8.5. O registro da receita vigente permanece
  histórico. Nenhuma mudança de runtime foi autorizada por essa decisão.
- [x] Decisão `R-03` (2026-10-28): removida a exigência de estimar esforço,
  custo ou prazo.
- [x] Decisão `R-05` (2026-10-28): o tracker F3 canônico será mantido em
  `pblabs-mcp-index`, por imagem publicada; checkouts apontam para ele em vez
  de manter cópias.
- [x] Decisões `R-06` a `R-09` (2026-10-28): metadata MCP usa schema externo
  de `server.json` e extensão operacional `pblabs.app.yaml`, com manifests em
  `pblabs-mcp-index` e sem dependência do Docker MCP Catalog; promoção exige
  VEX por CVE associado ao image ID e assinado pelo owner, herdando CVEs da
  imagem base; operações dependentes usam pin aprovado e janela única datada;
  suporte/limitação de cancelamento e deadlines é registrado por transporte,
  método e deadline, sem obrigação geral de implementar cancelamento.
- [x] `R-11` (2026-10-29): Trivy foi escolhido como scanner padrão e está
  instalado por Bill, que autorizou o agente a executar autonomamente o scan do
  candidato exato; cobrir todas as severidades, atualizar a Vulnerability
  DB e registrar versão, data da DB, SHA e image ID; preferir TAR do candidato
  sem montar Docker socket.
  O scan não aprova VEX, release ou promoção, que seguem os gates de `R-07`.

## 3. Backlog integral e critérios de aceite

O estado por ação após esta execução está na seção 6. Condições externas indicadas
continuam pendentes. Prioridade é a da ação de origem, não uma nova classificação.
Áreas abaixo são as apontadas pelo relatório; caminhos foram conferidos no SHA executor.

| Ação | Achado / P | Trabalho e áreas previstas | Dependência técnica / responsável | Evidência suficiente para verificar |
|---|---|---|---|---|
| A-001 | F-001 / P0 | Corrigir predicado de ownership em `nanobot/mcp_docker/broker.py`, incluindo inspect/mutate/hydrate/recover/start/exclude; vínculo de instância compatível | L06/D08; decidir adoção de containers históricos | Labels owner/managed-by/server-id ausentes ou divergentes recusadas antes de mutar; ID, estado e dados de fixture alheia preservados; fluxo próprio positivo |
| A-002 | F-002 / P1 | Segregar transporte de controle do Engine em `scripts/percival-i2-runtime-smoke.py`/harness e CI; não apenas retirar socket | L02; receita autorizada, IaC D-05 se aplicável | Unix e TCP negados de gateway/MCP; controlador e broker autorizados operam; Engine 27.x continua gate, sem override para esconder falha |
| A-003 | F-003 / P1 | Retirar conteúdo do pedido e argumentos dos logs INFO em loop/progress hook; metadados operacionais e transcript privado separados | Política de opt-in/retencão com bill | Canários sintéticos de pedido e argumentos ausentes de stderr/log operacional; sessão privada suportada permanece íntegra |
| A-004 | F-004 / P2 | Empacotar cliente TUI matching ou declarar TUI externa/origem aprovada em launcher/packaging; impedir download implícito do upstream como produto | B13/D01/D04 históricos | Cliente da revisão compatível, launcher e PTY reais; offline se alegar imagem completa; fallback classic explícito |
| A-005 | F-005 / P2 | Aplicar regra de permissão de config sensível no owner do config, sem mudar todos os writers genéricos | Decisão para arquivos existentes e backups; S2-C01 | Criação e replace com 0600 ou recusa documentada; backup restrito; fixture 0644 não preserva exposição inadvertidamente |
| A-006 | F-006 / P1 | Investigar readiness curta, igualdade de floats, branding WebUI e símbolos indefinidos em `scripts/d11/d9_rehearsal.py`; alinhar comando Ruff/CI | L14/L15/D03; ambiente lock/SDK/toolchains | Suíte, CLI, typecheck, lint e frontend pertinentes verdes no candidato; causas e scope de Ruff explicados; sem mascarar skips/retries; sem `ruff format` |
| A-007 | F-007 / P2 | Manter inventário fonte→imagem→instância, separando saved/observed/connectivity; preparar reconciliação no manager existente | D01/D03; owner e janela próprios para runtime real | Inventário datado e sanitizado; imagem e revisão efetivas identificadas; stopped sob demanda não vira falha por inferência |
| A-008 | F-008 / P2 | Reancorar triagem do Medium no candidato exato, hashes/código/testes e SBOM/scan com Trivy (`R-11`) | Vulnerability DB atualizada; candidato identificado; gate `R-07` | Scan Trivy de todas as severidades ligado a SHA/image ID e DB; decisão por CVE e VEX assinado pelo owner; CVEs herdados da imagem base seguem a postura por herança; sem mudar metadata para ocultar finding ou reaproveitar waiver de outra imagem |
| A-009 | F-009 / P2 | Integrar catálogo, aquisição, policy independente e export no manager/broker existentes; CAS/migração explícita | D07/D08/D09; C01/C02/C03; etapas 2/4/5 IaC | Matriz negativa de origem/digest/policy; export atômico sem segredo; estado canônico único; implementação local pode avançar no índice designado; adoção operacional depende de contratos compatíveis e gates próprios |
| A-010 | F-010 / P2 | Homologar bridge por app, método e deadline; erro/cancelamento/EOF e attach em `broker.py`/client/MCPProvider | D08; Notes, receita isolada; etapa 5 IaC; formato `R-09` | Correlação de respostas, calls concorrentes, EOF/timeout sem attach órfão. Bill havia limitado `resources/list/read` e `prompts/list/get` a Notes estático. **Follow-up do owner via V-PILOT Deep Research (2026-11-01):** templates são necessários; broker descobre `resources/templates/list`, encaminha somente templates anunciados e permite `resources/read` apenas em URI correspondente; MCPProvider expõe leitura como tool derivada read-only. Long calls recebem deadline broker de 150 s. Streaming e cancelamento permanecem fora do escopo. |
| A-011 | F-011 / P2 | Especificar restrições do produto e entregar requisito de preflight de writers/instâncias à IaC; produto testa o contrato que controla | Bill é owner único da IaC; implementar bundle/preflight e fixture consumidora | Fixture recusa segundo writer e segunda instância no daemon antes de mutar; mudar nome Compose não é isolamento de instalação |
| A-012 | F-012 / P2 | Definir e ensaiar shutdown/recovery carregado no broker, preservando store/journal e dados | Teste sintético concluído; manter em fixtures até necessidade operacional concreta | Calls ativas têm término/erro limitado documentado; restart reconcilia operação sem duplicação; não confundir idle/crash sintético com recovery real |

### 3.1. Dependências recebidas de outros projetos

Estas subtarefas complementares não alteram as 12 ações de origem.

| ID | Origem / execução aqui | Decisão e critério compartilhados |
|---|---|---|
| S2-NB-X01 | AgentMail A-006/A-008; Research A-005/A-009; Khan A-001/A-002/A-008; OSM A-008 e Weather A-005: implementar perfis explícitos de mounts, init, secrets por arquivo e lifecycle conforme S2-C01 | Default do broker Percival: acesso host amplo R/W, com máscaras/exclusões de superfícies de controle, estado e credenciais conforme B23–B25; sem acesso direto ao socket. Cada app declara e configura seu perfil: `[]` para nenhum bind, mounts estreitos quando necessários; não depender do default para stateless. Aumentar escopo de perfil configurado exige confirmação/auditoria; teste do consumidor |
| S2-NB-X02 | Khan A-005 e gates de qualificação dos MCPs: receber scans/manifests por candidato e coordenar o CI do gateway quando exigido | Evidência por SHA/image ID/manifest digest e DB; CI remoto não fechado por teste local; retorno para cada plano MCP |

O risco de rotação da chave de teste do Deep Research foi explicitamente aceito
em `R-01`; este plano não deve solicitar nem executar essa rotação. A entrega por
arquivo continua sendo requisito de configuração, sem implicar revogação da chave.
Nunca incluir o segredo em evidência ou plano.

## 4. Ordem dos lotes e dependências

1. **Lote NB-1:** A-001, A-003 e A-006; A-002 após receita de ensaio adequada.
   O P0 deve estar comprovadamente fechado antes da integração pelo broker.
2. **Lote NB-2:** A-005 e S2-NB-X01 com revisão mínima de S2-C01; A-004 e A-008
   na qualificação. A-007 prepara inventário sem trocar pins reais.
3. **Lote NB-3:** A-009/A-010 após contratos/ADR; A-011 com a IaC, A-012 após
   retomada de escopo; S2-NB-X02 com candidatos e gate de distribuição.
4. Depois do deploy da imagem Percival, o teste completo será feito diretamente
   pelo agente com prompts de teste para o servidor MCP; definir casos e resultados
   esperados antes da execução. O deploy não ocorreu nesta revisão e não é inferido
   do push de código. `R-03` remove qualquer requisito de dimensionamento prévio.

Alterações em ownership podem impedir adoção de recursos legados: recusar adoção
não comprovada é preferível a remover recurso de outro dono. Dados e rollback são
preservados. Não há requisito de estimar esforço, custo ou prazo (`R-03`).

## 5. Qualificação e condições de conclusão técnica

- [x] Regressões de A-001/A-003/A-006 passaram; smoke repetido no candidato local
  atual. Nenhum teste replica literalmente o predicado de ownership.
  - [x] Gates locais: `pytest` amplo 9.209 passed/49 skipped e CLI serial 160 passed;
  `basedpyright` 0 erros/avisos; `ruff check .` passou. WebUI pertinente: 100 testes
  de `remote-instances`, 87 de `app-layout`, lint e build passaram; `npm ci --ignore-scripts
  --dry-run` passou. Não foi executado `ruff format`. A suíte local Python 3.14.8
  foi executada (detalhes em E3 abaixo). CI remoto foi verificado no SHA
  `9735441c315b12a792476a629df1beeac1893fa8`, run `Test Suite` #64, com Docker,
  Python 3.14, Python 3.12, Arch e MCP broker smoke aprovados; WebUI/TUI foram
  corretamente skipped pelo filtro de paths. Ver E11.
- [x] Build e smoke com fixtures sintéticas; imagens gateway/broker separadas e
  proveniência local registrada. Sem push/publicação.
- [x] Reconciliar os estados `V-*` por candidato exato em E16 e no coordenador IaC
  §4.3. O CI #67/SHA `5e6b2b68` valida código sem diff em `nanobot/`, `tests/` e
  Dockerfiles até `035735b8`, mas não substitui runtime-smoke dos image IDs locais
  nem aceite de cada app. O smoke em DinD exato está em E16; falta a interação
  por prompts de LLM no agente.
- [x] `V-PILOT` **diferido neste encerramento.** A rodada E25 ficou inconclusiva
  e não foi repetida. Deploy e VPS já estavam fora deste plano (§8.1). O critério
  de encerramento exige o V-PILOT só quando o plano inclui aceite end-to-end
  pós-deploy. Este encerramento não inclui esse aceite e não o trata como feito.
- [x] Runtime real: **não autorizado agora.** D-1 (item 29) recusa recriar os
  servidores MCP em execução. Nenhuma mutação de frota foi feita neste encerramento.
- [x] Trabalho de checkout deste plano: commitado localmente, inclusive `ca7e04fa`
  e o registro destas decisões. O push **não** faz parte deste encerramento: D-5
  (item 31) o deixa para o final da sequência, depois dos planos 02 e 03. A
  verificação remota continua por acontecer.

Evidências locais podem fechar antes de dependências externas. Uma dependência
permanece aberta até seu resultado ser observado ou Bill decidir explicitamente
diferir/aceitar a limitação; não exige handoff ou aceite de outro owner.

## 6. Penúltima etapa — documentar a execução neste plano

- [x] Atualizar ações/lotes, mapeamento L*/D* disponível, comandos/ambiente, testes,
  SHA inicial/candidato, resultados e limites; evidências sintéticas ficam no scratch
  privado indicado abaixo. A limpeza documental de 85 arquivos foi commitada em
  `c185b51a`; alterações Stage-2 posteriores foram commitadas e enviadas a `main` em
  `51a5d3821bce6082bd448dcd9cd8b9e213cad95b`. Esse push contém código e documentação,
  não imagem publicada, release nem deploy. Referências quebradas no `AGENTS.md` e
  `.positronic/PROJECT.md` foram alinhadas ao tracker vigente.
- [x] Acrescentar à seção 9 do relatório de origem revalidação parcial de E7/A-011,
  E10/A-008 e limites atuais de CI/TUI/manager/piloto; preservar baseline e veredito
  histórico. Os gates que não foram reexecutados continuam explicitamente pendentes.
- [x] Sincronizar o estado S2-NB nas seções 3/7 do plano coordenador IaC, incluindo
  decisões posteriores de Bill, resultado E10 e a evidência E7/A-011 desta iteração.
  As alterações foram commitadas localmente em IaC `79cb3ad`; esse checkout não tem
  remote configurado, portanto não houve push.
  **[Corrigido em 2026-11-30]** O checkout IaC **passou a ter** remote
  `bill-kopp-ai-dev/positronic-bean-IaC` e HEAD `0cf089b`; o push descrito acima
  ocorreu depois. Ver §8.13.

| Data / owner | Ações / achados | SHA inicial → final | Mudança e evidências locais | Resultado / V-* / pendências |
|---|---|---|---|---|
| 2026-10-28 / executor local + bill | A-001/A-002/A-003/A-004/A-005/A-006/A-008 verificadas localmente; A-007 parcial por escolha do owner | HEAD inicial `8c2ac64b68e8428dd1ed38e4474a7e4c91f26720`; alterações de produto commitadas em `a51802103a1cfac26e394e469f757fff1072784b`. O candidato F2 foi construído antes do commit, em worktree dirty, com source-diff `3cf4719bf4bdf7b2fd35ae77f7e5aa071bfbc3b8e5ff53563c45d29883577b1a`; não é release/clean-SHA candidate. | Gateway `sha256:301d1a58d6e6e6682c728facc60df47bef72370017e7d7bcec99f1ef898367ac`; broker `sha256:e9343df917b971a6a907670f8029bbff3aabb1ef09d0cf669339802c30636d88`; smoke Engine 27.5.1 completo em `~/.positronic/runtime/tmp/opencode/percival-stage2-8c2ac64/i2-_pclfmoo/results.json`; pytest 9.209 + CLI 160, BasedPyright/Ruff/WebUI/TUI gates verdes | A-007 foi deixada parcial por Bill; A-009–A-012 dependentes/abertas; sem piloto, CI remoto, release, push ou runtime real |
| 2026-10-29 / executor local + bill | E5/S2-NB-X01 parcial; A-004 atualizado; A-012 verificada em fixture | HEAD `c185b51a9df72dca1c52dd4db1c391adfe9a12af` mais worktree modificado; sem candidato limpo. Notes consumido a partir do checkout local HEAD `7101caea83f74ed97f975df22aef2e587978d944`, preservando a exclusão documental preexistente `docs/search-benchmark.md`. | `tests/mcp_docker`: 98 passed; BasedPyright 0 erros; Ruff passou; WebUI MCP 17 passed, lint/build passaram. Bun 1.4.4 oficial: `check`, 255 testes, build, PTY smoke, notices e archive Linux x64 passaram; testes wheel/launcher/package: 49 passed. A-012 DinD Engine 27.5.1: chamada em voo completou; SIGTERM/drain exit 0 em 4,40 s; restart reconciliou mesma instância (ID estável, RestartCount 0). Notes profile DinD: 12 tools registradas, `notes_write`/`notes_read` passaram, mount protegido recusado e vault sintético limpo ao remover DinD. | A-004 continua parcial: proveniência por arquivo/hunk, SHA limpo, B13 e CI remoto abertos. A-007 segue adiada. A-009/A-010/A-011 e outros consumidores X01 continuam dependentes de contrato/índice/ADR. A-012 tem aceite local sintético, não runtime real/piloto. Sem alteração dos containers Percival ativos, publicação ou release. |
| 2026-10-29 / executor local | A-010 implementada e homologada em fixture descartável; C02 aprovado por Bill | HEAD `c185b51a9df72dca1c52dd4db1c391adfe9a12af`; worktree sem commit/candidato limpo. ADR C02 aprovado em conteúdo, ainda sem SHA commitado. Tags locais de smoke e image IDs estão no resultado I2; labels `GIT_SHA` apontam para HEAD-base e não constituem identidade de release. | Broker encaminha `resources/list/read` e `prompts/list/get`, descobre capacidades anunciadas/paginadas, valida IDs de resposta e restringe `read/get` a URI/nome descoberto. MCPProvider mantém allowlist de tools independente, registra extras para managed servers explicitamente configurados, e wrappers revalidam active/running/source. Notes DinD exercitou tool read/write, recurso estático e dois prompts em chamadas concorrentes; cleanup pelo manager. `tests/mcp_docker/test_broker.py`, `test_contract.py` e `tests/tools/test_mcp_tool.py`: 189 passed; Ruff e BasedPyright dos módulos alterados sem erros. | A-010 passou localmente em Engine descartável 27.5.1; streaming, resource templates e cancelamento seguem fora do escopo acordado. Permanecem sem SHA limpo, CI remoto e homologação de release/runtime/piloto. |
| 2026-10-29 / Bill + Positronic | Decisões de ownership, Trivy, índice, C02, A-007/A-012 e teste pós-deploy; build e scan local | `c185b51a9df72dca1c52dd4db1c391adfe9a12af` → `51a5d3821bce6082bd448dcd9cd8b9e213cad95b`; commit foi enviado a `origin/main`. Após isso, `93559579` registrou R-11 localmente; é um commit posterior ainda não enviado. O plano está sendo atualizado neste worktree. | Bill confirmou ser owner único do Percival, servidores MCP e IaC da Positronic Bean Labs; definiu `/home/bill/Projects/pblabs-mcp-index` como local de trabalho do índice; C02 permanece no workspace IaC sem SHA/commit como pré-requisito até migração futura; A-007 após o próximo ciclo; A-012 fica em fixtures salvo necessidade operacional; teste completo do MCP no agente por prompts após deploy. Build limpo do SHA `51a5d382`: gateway ID `sha256:1fef7c37b5a33408fd0fb68693ebf62ca9e7f393506d0e8de895a78cdd2219ed`; broker ID `sha256:c52891eefd78218882b3e7e75dab74e24748a6b3ec25af171cda273894f30c70`. Trivy 0.76.1, DB `UpdatedAt 2026-10-29T13:09:46Z`: 1 MEDIUM no gateway (`CVE-2026-49138`, nanobot-ai 0.1.0, fix 0.2.1), nenhum CVE no broker, nenhum secret/misconfiguration reportado; SBOM CycloneDX 1.7 com 237/46 componentes. | A postura/VEX do MEDIUM, CI do SHA, implementação IaC A-011, perfis por app e teste pós-deploy permanecem abertos. Sem publicação de imagem ou alteração de runtime. |

### 6.2. Evidência desta iteração — 2026-10-29

- **E5 / confirmação de aumento de escopo:** `DockerMcpService.act("configure")`
  agora recusa ampliação de mounts restritos para Full ou rede `none` para `bridge`
  sem `expected_confirmation == server_id`. A WebUI envia o valor digitado. O audit
  registra `scope_change` com enum permitido (`host_mounts_to_full`,
  `network_none_to_bridge` ou ambos), sem guardar paths ou secrets. Teste direto cobre
   ausência/valor errado antes de broker calls, sucesso com confirmação e leitura do
   audit; regressão WebUI exige que a confirmação siga na mutation.
- **E5 / perfil Notes:** imagem construída no DinD isolado a partir do checkout local
  Notes HEAD `7101caea83f74ed97f975df22aef2e587978d944`, sem incluir a exclusão
  documental preexistente no contexto Docker. Image ID local Notes:
  `sha256:ef440f295966b0c6e9fcfff084b64ea05bb9c4a8b3e7000c305e6b41aa578402`.
  Docker Server observado: 27.5.1 no DinD acima. Manager configurado somente no DinD com
  `mounts=["/notes-profile-scratch/notes-vault"]`, `network="none"` e
  `PERCIVAL_NOTES_VAULT_PATH=/host/notes-profile-scratch/notes-vault`. Handshake
  registrou 12 tools; `notes_write`/`notes_read` com conteúdo sintético passaram.
  Tentativa de ampliar mount a `/var/lib/docker` foi recusada e o perfil salvo
  permaneceu estreito. Notes foi excluído pela API do manager, depois DinD e scratch
  foram removidos. Isso testa perfil de consumidor em fixture; não homologa release,
   manager real ou piloto.
- **E6 / extensão aprovada e homologação local:** Bill decidiu implementar
  resources/prompts na bridge Notes e aprovou C02 em 2026-10-29. Broker e MCPProvider
  encaminham `resources/list/read` e `prompts/list/get`, respeitam capabilities
  anunciadas no `initialize`, paginam discovery e verificam correlação de IDs; o
  broker limita `read/get` às URIs/nomes descobertos. Tools mantêm allowlist própria;
  wrappers revalidam active/running/source. Notes foi exercitado via manager no DinD
  Engine 27.5.1: tool read/write, resource estático e dois prompts em chamadas
  concorrentes; o driver validou o mount sintético estreito e excluiu o servidor pelo
  manager. O I2 smoke completo, incluindo ausência de attach órfão após as chamadas,
  passou: `/home/bill/.positronic/runtime/tmp/opencode/i2-wx29as0p/results.json`.
  Última execução inclui novos testes de EOF/timeout com subprocesso simulado e ID
  divergente: 189 testes focados passaram; Ruff e BasedPyright focados passaram.
  Imagens de smoke (não-candidatas) registradas no JSON: gateway
    `sha256:7a33ad1164ee0abd9c2e3a9abcc8b4f190fefb92af1bfba000a80a6c07941002`, broker
   `sha256:11c5a42f360a00760dc4a6fcc2905cce6f134fb6d51ad5b912c84a0793313f0a` e Notes
   `sha256:9680e3866e55133c5ad53db4b5b9ddbd3524649a794dc60b5e04b6def0ee0c71`.
    Foram construídas de worktree dirty com `GIT_SHA` igual ao HEAD-base; IDs/tag provam
    o par usado no ensaio, não a identidade de um candidato.
- **E6 / matriz R-09 de método e deadline:** `initialize`, `tools/list/call`,
  `resources/list/read` e `prompts/list/get` são encaminhados somente se as
  capabilities correspondentes forem anunciadas; `notifications/initialized` recebe
  202. Listagens paginam; `read` exige URI estática descoberta, `get` exige prompt
  descoberto e chamadas de tools continuam sob allowlist/disabled gate. Resposta com
  `id` diferente do request é recusada (HTTP 503). Broker response wait = 18 s; attach
  é encerrado e aguardado até 5 s em timeout/EOF, com cleanup unit-testado. A smoke
  Notes cobriu concorrência; timeout/EOF de attach foram exercitados com subprocesso
  simulado, não por espera real de 18 s em DinD. Streaming, templates de resource e
  cancelamento não são suportados/não reivindicados no escopo atual.
- **E8 / A-012:** o DinD `docker:27.5.1-dind` foi iniciado com digest verificado
  (`sha256:aa3df78ecf320f5fafdce71c659f1629e96e9de0968305fe1de670e0ca9176ce`), acesso restrito a `127.0.0.1`, e scratch sintético
  privado. A fixture `tests/mcp_docker/fixtures/a012/` expõe uma tool `delay` e grava
  marker no path sintético. Broker e gateway foram construídos localmente em imagens
  de teste; não são candidatos de release. O stop do broker enviou SIGTERM enquanto
  a chamada estava comprovadamente em voo; resposta completou em 4,40 s, logs
  registraram drain e exit code foi 0. Após `docker start` e `MCPProvider.connect`,
  a tool voltou a funcionar sem criar outro container. Os containers de teste foram
  removidos através do manager/API e o DinD descartável foi removido.
- **A-004 / Bun:** Bill decidiu atualizar para a release estável mais recente;
  em 2026-10-29 era Bun 1.4.4, release oficial de 2026-10-22, commit
  `38afee6c84fcf48c0edb2466aa4b27d287a59c30`. O asset Linux x64 foi conferido contra
  o digest publicado pelo GitHub (`sha256:bf8ccbfb2b0b80159e0f9a6d15c55317add8077534dbc6130a3edb52fccb395c`). A nota de licença do
  mesmo tag foi comparada byte a byte e tem SHA-256
  `362fe32c954ec829240bd7429c53d705eef08c6bfa45ffc2d02005f857cba4dd`.
  Alterados os pins de CI/release, `@types/bun`, lockfile, materiais de relinking,
  release notices, wheel/archive packagers e documentação de release. Artefato gerado só
  localmente; B13, provenance map e CI remoto continuam pendentes.
- **CI remoto — estado em 2026-10-29:** run #52/`40862581288` ainda não tinha sido
  verificado. A consulta sem a configuração padrão do GitHub CLI retornava 404/não
  autenticado; esse registro antecede a autenticação local e a reconciliação feita em
  2026-10-30 abaixo.
- **E10 / A-008 — build limpo e scan Trivy (2026-10-29):** criado worktree detached
  limpo em `/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-20261029-51a5d382`
  no SHA `51a5d3821bce6082bd448dcd9cd8b9e213cad95b`. Builds locais com os Dockerfiles
  versionados produziram `linux/amd64` gateway tag `percival-gateway:0.1.0-51a5d382`,
  Docker image ID `sha256:1fef7c37b5a33408fd0fb68693ebf62ca9e7f393506d0e8de895a78cdd2219ed`,
  e broker `percival-mcp-broker:0.1.0-51a5d382`, ID
  `sha256:c52891eefd78218882b3e7e75dab74e24748a6b3ec25af171cda273894f30c70`.
  Labels OCI `org.opencontainers.image.revision` nos dois apontam ao SHA completo.
  TARs foram salvos no scratch privado e escaneados via `trivy image --input` com
  Trivy 0.76.1; nenhuma imagem foi publicada nem scanner container recebeu Docker
  socket. Vulnerability DB `UpdatedAt=2026-10-29T13:09:46.269823229Z`, baixada
  `2026-10-29T16:53:22.488269009Z`; checks bundle foi atualizado. Scan de todas as
  severidades, misconfiguration, secrets e licenses: gateway tem 1 MEDIUM
  `CVE-2026-49138` no pacote PyPI `nanobot-ai 0.1.0`, Trivy indica versão corrigida
  `0.2.1`; broker sem CVEs. Nenhum secret ou misconfiguration foi reportado; Trivy
  detectou zero arquivos de configuração. O scan não assina postura `not_affected`.
  A imagem gateway foi identificada como Debian `forky/sid`; Trivy emitiu aviso de
  que essa versão não consta na lista EOL. CycloneDX 1.7 SBOMs: gateway 237
  componentes, broker 46. Artefatos: `percival-stage2-20261029-51a5d382-{gateway,broker}-tar-scan.json`,
  `...-{gateway,broker}-tar.cdx.json`, e TARs homônimos sob
  `/home/bill/.positronic/runtime/tmp/opencode/`. SHA256 TAR gateway
  `7024dfd9d1d881b5f30bab5086e7c1d444aa909ec2c19a9cdffb396944e5d6d7`, broker
  `7f0f03be69e688f71429a96ac1e83210e59e21f1568488f184154203a17ddc64`. SBOM SHA256:
  gateway `7dff04fe9c806a74f117b165190122d553a4ad8b0b11922b54a3da5a41dacf4e`, broker
  `e7062a0d078a526d507dc4f9fb3e69376b8fe9538b8668bf9c35a1f7c399a160`. Scan JSON
  SHA256: gateway `c30ced4b3ac42e5ad35d1ed38cebe0addc0f9358d1317ca94d41e91048cf46f0`,
  broker `2f89b2ad43f6f1e189c1aaf804026400bcd833be6ea082d35c5c7fde2d359b9e`.
  Próximo gate: reavaliar o MEDIUM contra código/testes e decidir postura para esses
  image IDs; não reutilizar VEX de candidato anterior.

#### E7 — A-011: preflight e consumidor (2026-10-29)

Bill aprovou o desenho de identidade do Engine mais recursos Docker com nomes
globais determinísticos para claim e exclusão mútua. A IaC contém agora
`scripts/preflight.py` e `docs/preflight.md`; o Percival contém a fixture
`tests/mcp_docker/fixtures/a011/consumer.py`. A claim durável
`pblabs-installation-claim-v1` aceita retries da mesma instalação e recusa outro
ID ou labels divergentes. O recurso temporário
`pblabs-installation-writer-v1` serializa comandos concorrentes no mesmo daemon;
uma interrupção deixa o recurso presente e falha fechada até inspeção explícita.

Verificação: `python -m unittest discover -s tests -p 'test_preflight.py' -v`
passou (1 teste). Em DinD descartável `docker:27.5.1-dind`, a fixture Percival
foi executada simultaneamente duas vezes contra o mesmo Engine: exatamente uma
execução completou (exit 0) e a outra recusou (exit 2); uma instalação com ID
distinto também recusou sem executar o comando e sem alterar os recursos Docker.
O lock temporário foi removido e o daemon descartável encerrado. Isso não altera
o runtime ativo. O bootstrap/bundle canônico ainda não existe neste workspace;
integrar o wrapper quando esse ponto de entrada for implementado. **[Corrigido em
2026-11-30]** O entrypoint `bootstrap/install.sh` e `scripts/bundle.py` **existem**
na IaC (HEAD `0cf089b`), com ADR `2026-10-30-iac-a011-bundle-provenance.md`; o
que continua ausente é a instalação em host real. Ver §8.13.
IaC foi commitada em `79cb3ad25fc1c8b8125729fdb88ee20770f69b47`; a fixture e o
provenance map Percival em `22b9e33c7aaecfb0e87184e76e2498d0eec9fcec`; a fundação
do índice local em `6a23188ef24d1beebaec7c74f2e94d9dbf6f3748` (sem remoto).

### 6.1. Estado por ação em 2026-10-28

| Ação | Estado nesta execução | Evidência / dependência restante |
|---|---|---|
| A-001 | Verificada localmente | `_inspect()` falha fechado sem owner/managed-by/server-id/UUID; testes negativos e `exclude` preservam fixture sem ownership; smoke exercitou o broker em Engine 27.5.1. Nenhum container real foi alterado. |
| A-002 | Verificada localmente e em CI remoto | Causa do 143: `docker exec` externo não encaminhava stdin ao `python -`, então `wait()` aceitava EOF/exit 0 sem executar probes e o gateway era parado durante startup. `-i` agora é encaminhado nos níveis externo/interno; env Compose é reescrito do estado corrente. Smoke final completo: TCP Engine negado no gateway, broker/controlador operantes; sem endpoint TCP publicado no host. CI do SHA `9735441c` passou no run #64, incluindo smoke MCP com Engine 27.5.1. |
| A-003 | Verificada localmente | Logs INFO só registram metadados; canários de argumentos/conteúdo ausentes; full pytest preserva transcript privado e resultados de tool. Política bill: sem opt-in de conteúdo. **[Corrigido em 2026-11-30]** O default de `SessionPolicy.log_content` passou a `False` (`nanobot/session/manager.py:170`), alinhando o código com essa política. É a decisão **D-2** (item 27 de §8.3), que fecha W-21; o teste de política de sessão foi reconciliado e validado nos dois sentidos. |
| A-004 | Aceite local; provenance map gerado; gates de release pendentes | Fallback/download HKUDS removido; wheel candidate Linux x64, build TUI e PTY smoke passaram localmente com Bun 1.4.4. Foi gerado mapa Git file/hunk de 91 arquivos/2.516 hunks para o SHA `51a5d382` em `docs/provenance/tui-lineage-51a5d382.md`. O mapa preserva os autores/commits registrados por Git; não é opinião jurídica. No run #64 a job TUI foi skipped pelo filtro de paths; B13 continua revisão/assinatura de Bill e não houve publicação. |
| A-005 | Verificada localmente | `save_config` força 0600 em toda substituição, inclusive config existente permissiva; backup root/diretórios 0700 e manifest 0600. Fixture validou 0644→0600 e modos de backup; smoke final verificou reparo do config sintético; nenhum arquivo real foi alterado. |
| A-006 | Verificada localmente e em CI remoto | Corrigidos timeout de startup do teste concorrente, igualdade float de TTL, dois títulos de documento rebrandados para `Percival` e lint do D9; CI alinhado para `ruff check .`. Python 3.14/coverage, Python 3.12 compatibilidade e Arch passaram no run #64; WebUI/TUI foram skipped pelo filtro de paths, com gates locais registrados acima. |
| A-007 | Verificada após o ciclo — manager, imagem ativa, estado e conectividade MCP confirmados | Docker e configuração do manager concordam no pin A `sha256:ef4082…`, active/running, CAS global/notes 20/6; manager mostra MCP connected, gateway intent e Docker running, 12 tools observadas. `notes_get_status` pós-rollback respondeu operacional, Status OK e sem mutações. Transição final está committed; nenhuma recuperação pendente foi indicada. Anomalia de audit com committed duplicado permanece registrada para triagem separada. |
| A-008 | Scan do candidato exato concluído; postura aprovada para o artefato citado | Gateway e broker foram construídos em worktree limpo do SHA `51a5d382` e exportados para TAR. Trivy 0.76.1, DB `UpdatedAt 2026-10-29T13:09:46Z`: 1 MEDIUM `CVE-2026-49138` no gateway (`nanobot-ai 0.1.0`, fix indicado `0.2.1`); broker sem CVEs. Scan também não reportou segredos nem misconfigurations (0 arquivos de configuração detectados). SBOMs CycloneDX 1.7: 237 componentes gateway, 46 broker. Bill aprovou `not_affected / vulnerable_code_not_present` em 2026-10-29 apenas para gateway image ID `sha256:1fef7c37…`; decisão registrada em E12 e artefato OpenVEX owner-approved. Sem promoção ou autorização de release. |
| A-009 | Integração local e aprovação dos seis manifests concluídas; distribuição e aquisição fora do escopo atual | Índice continua local em `/home/bill/Projects/pblabs-mcp-index`, sem remote e com catálogo vazio. Bill aprovou os seis manifests para metadata/perfis; seu estado `manifest-approved` não significa release aprovada nem catálogo elegível. Integração manager/broker, policy independente read-only, aquisição limitada por digest/plataforma, migração CAS e export foram testados localmente. Claim no MCP Registry, publicação/migração do índice, publicação de imagens/releases, digests reais e pulls/instalações ficam explicitamente fora deste plano e exigem novo escopo/autorização futura. Nenhum MCP real foi adquirido ou instalado. |
| A-010 | Bridge revalidada localmente; pós-deploy pendente | Notes e bridge resources/prompts passaram em DinD e no candidato limpo documentado; na revisão atual, 190 testes `test_broker.py`, `test_contract.py` e `test_mcp_tool.py` passaram no checkout. Run #64/SHA `9735441c` permanece evidência CI histórica; não houve novo CI autenticado. O teste completo do MCP diretamente pelo agente requer deploy autorizado e alvo que Bill confirmará depois. Streaming, resource templates e cancelamento seguem fora do escopo acordado. |
| A-011 | Integração local ao entrypoint canônico concluída; instalação de bundle P0-C ainda não implementada | IaC tem `scripts/preflight.py` e novo `bootstrap/install.sh`, que executa o bundle local sob claim/lock do daemon; teste de integração comprova encaminhamento de argumentos e recusa de outra instalação antes de executar o payload. Fixture Percival permanece em `tests/mcp_docker/fixtures/a011/`. Testes IaC: 2 passed; `bash -n` e `git diff --check` passaram. Não há fetch, validação ou instalação real de bundle nem mutação de daemon real. **[Corrigido em 2026-11-30]** Os testes da IaC são **5**, não 2 (`python -m unittest discover -s tests -p 'test_preflight.py'`), e o `bundle.py` com fetch/attestation existe; falta a instalação em host real. A condição "produto testa o contrato que controla" segue **pela metade**: nenhum teste do Percival consome `tests/mcp_docker/fixtures/a011/consumer.py` (W-22). |
| A-012 | Encerrada nesta fase com aceite fixture-only | DinD isolado validou chamada em voo, SIGTERM/drain e restart/reconcile (§6.2). Bill decidiu manter em fixtures até necessidade operacional concreta; não fazer ensaio real agora. Se surgir necessidade, definir alvo, janela, carga, backup, critério de parada e autorização do owner antes de executar. |

#### E11 — CI remoto do Percival (2026-10-29)

No SHA `9735441c315b12a792476a629df1beeac1893fa8`, GitHub Actions `Test Suite` #64
(https://github.com/bill-kopp-ai-dev/nanobot/actions/runs/40961513538) concluiu com
sucesso. Passaram os jobs Docker (build, Compose/API/auth, SSH, dependências,
manifests e SBOM), Python 3.14 (lint, BasedPyright, cobertura e CLI), Python 3.12
(compatibilidade e CLI), Arch pinado e MCP broker smoke com Engine 27.5.1. O smoke
exerceu topologia gateway+sidecar, operações/guards e token UID/GID 1000, modo 0640;
o log confirmou conexão MCP e 15 capabilities anunciadas pelo servidor fixture. O
driver foi corrigido para enviar `mounts: []` explicitamente ao `configure`, como
exige o contrato. WebUI/TUI foram skipped pelo filtro de paths, não falharam; seus
gates locais anteriores permanecem evidência distinta. A-002 tem CI remoto verificado
e A-010 tem suíte/typecheck remotos. Release e teste pós-deploy permanecem separados.
Nenhuma imagem foi publicada nem runtime alterado.

O smoke final registra ainda gateway/API exit 0 em idle, broker exit 143 sem drain,
stdio EOF exit 0, pair recreation/hydrate e identidade alternativa UID/GID 1001.
Os arquivos de imagem tar e resultados estão fora do checkout em
`/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-8c2ac64/`; não contêm
credenciais reais. O scan usou apenas os tarballs e cache Trivy local, sem montar o
Docker socket no scanner.

## 7. Última etapa — atualizar o plano coordenador

- [x] Reler o [stage-2 geral](../../../positronic-bean-IaC/docs/plans/2026-10-27-iac-v1-stage-2-remediation-plan.md);
  atualizar **S2-NB na seção 3** e acrescentar retorno na **seção 7**, com ações
  verificadas/abertas, SHA/evidências, dependências liberadas e condições externas.
- [x] Informar efeitos sobre M1/etapas 2–5; preservar retornos de outros projetos.
  Sem acesso à IaC: entregar resumo e ficar **aguardando sincronização**. Somente
  declarar concluído quando os aceites e o retorno estiverem atendidos; registrar
  parcial/bloqueado se houver pendências, sem converter transferência em solução.

## 8. Plano de execução para os itens ainda abertos

**Revisão:** 2026-10-30. **Owner único do produto, trabalho e decisões:** Bill Kopp
(`bill.kopp.dev@gmail.com`), Positronic Bean Labs. **Executor técnico:** Positronic.
Este plano detalha a execução
dos resíduos identificados em S2-NB e não substitui este tracker nem o plano
coordenador IaC. O relatório de itens abertos de 2026-10-28 e o guia de ações do
owner são fontes de contexto; decisões posteriores listadas na seção 8.3 deste tracker
prevalecem onde houver divergência. Critérios e evidência precisam ser revalidados
antes de declarar aceite. Para detalhes operacionais de CI, manager, contratos e
preflight da IaC, ver o [guia de ações do owner](02-2026-10-29-stage-2-owner-actions-guide.md).

### 8.1 Regras de execução e fronteiras

- Fechar decisões/documentos comuns que destravam vários itens; executar em paralelo
  tarefas independentes. Uma decisão de Bill registrada uma vez cobre os projetos e
  artefatos explicitamente incluídos nela; não pedir novo aceite em cada repositório.
  Decisão não prova implementação, e teste local não prova resultado remoto.
- Escopo deste plano: A-007 e resíduos de A-002/A-004/A-008; A-009–A-012;
  S2-NB-X01/X02; reconciliação dos trackers L*/D*; revalidação da seção 9 do
  relatório de origem; atualização do plano coordenador IaC. A-001/A-003/A-005/A-006
  e o aceite local já registrado de A-004/A-008 são preservados, sem repetição
  desnecessária de testes se as fontes/evidências permanecerem aplicáveis.
- **Registro mestre, não lista de tarefas.** Este tracker guarda decisão,
  evidência e estado por ação. O trabalho executável da campanha mora nos
  documentos de execução: o [plano de remediação da auditoria](03-2026-11-30-audit-remediation-plan.md)
  (W-01…W-28, achados de 2026-11-30) e os lotes E0–E9 da §8.2 abaixo. As
  **ações do owner** — o que exige conta, organização, política ou decisão
  dele — estão no [guia do owner](02-2026-10-29-stage-2-owner-actions-guide.md).
  Um item de tarefa não é registrado duas vezes: a §8.2 e o guia descrevem
  o que foi executado e o que exige o owner, não uma segunda lista.
- O push de código ao `main` em `51a5d382` foi explicitamente solicitado por Bill e
  concluído; ele não publicou imagem/pacote, não criou release e não alterou runtime.
  A decisão de realizar teste completo por prompts no agente após deploy define o
  método do teste, mas não é execução do deploy nesta revisão. Publicação de artefato
  e alterações no runtime continuam fora do escopo executado aqui.
- Bill é owner único do Percival, das aplicações MCP relacionadas e da IaC, e também
  o único trabalhador desses projetos; não existem handoffs ou aprovações de terceiros.
  A-011 tem implementação local e integração ao entrypoint `bootstrap/install.sh`
  verificada em fixture (E15); aquisição/autenticação/validação de bundles P0-C e
  instalação real continuam fora do que esse wrapper implementa.
  A-012 permanece em fixtures até haver necessidade operacional;
  eventual ensaio real deve ter alvo, janela, carga, backup e critério de parada.

### 8.2 Sequência de trabalho e aceites

| Lote | Itens | Trabalho / critério verificável | Dependências técnicas / responsável único |
|---|---|---|---|
| E0 — Reconciliação | Preparação, L*/D*, estado atual | Relê `AGENTS.md`, workflow, contratos, runbook, handoff e Git; trackers antigos permanecem obsoletos e referências históricas são proveniência, não fonte de execução. Atualiza baseline SHA/worktree e distingue evidência local, externa e histórica. | Bill é owner e decisor único. Acompanhar dependências reais no plano; não criar handoffs ou aceite adicional entre projetos de Bill. |
| E1 — Contratos e ADR | S2-C01, S2-C02, S2-C03; habilita A-009/A-010/X01 | Estado-base desta etapa: C01/C03 com conteúdo aprovado por Bill no SHA IaC local `bf9c25201453f1f9c89b9a49030def4b2a053599`; C02 aprovado sem exigir SHA agora. O índice local tinha schemas, seis manifests draft e catálogo vazio. | **Atualização:** integração dos perfis/schema 0.2 ao manager/broker foi implementada e testada localmente em E14/E15. Permanecem sem release OCI/digests, claim autenticado e pipeline; ver E14 e §8.3 item 19 para estado atual. **[Corrigido em 2026-11-30]** O índice passou a ter remote `bill-kopp-ai-dev/pblabs-mcp-index` e foi publicado. |
| E2 — A-007 + trackers | A-007, NB-11 | A→B, `notes_get_status`, rollback B→A e confirmação pós-rollback passaram. Estado final: pin A, running/connected, CAS 20/6, 12 tools observadas, backup do pin B com checksum válido. | A-007 verificada após o ciclo. A elevação falhou previamente com mensagem de senha rejeitada; UI mapeia erros HTTP distintos para esse texto. Gateway/broker não mostram restart durante a janela observada. Duplicidade de eventos audit `committed` em cada update-image permanece anomalia de auditoria separada. |
| E3 — A-004 residual + A-002 residual | A-004/B13; A-002/CI | Estado observado naquela coleta: Bun 1.4.4 e materiais alinhados; mapa Git file/hunk de `51a5d382` (91 arquivos/2.516 hunks) em `docs/provenance/tui-lineage-51a5d382.md`; build/PTY TUI e CI remoto ainda pendentes naquele momento. O mapa não é avaliação jurídica. | **Reconciliação posterior:** build/PTY local passou (E6), CI #67 passou TUI/WebUI para `5e6b2b68` (E15) e o candidato limpo atual está em E16. B13 continua pendente. Os gates ambientais e #52 descritos aqui são histórico daquela coleta, não estado atual. |
| E4 — A-008 + S2-NB-X02 | Gate de segurança/distribuição | Registro-base de `51a5d382`: Trivy encontrou 1 MEDIUM no gateway e 0 no broker; código contém fix upstream `545294c`; VEX foi então draft e sem decisão. | **Atualização E21:** hardening broker e candidato clean Debian stable/OpenSSH 10.6p1 passaram Remote SSH e I2 DinD. SBOM/rescan exatos em E21. VEX draft PURL-scoped foi validado pelo Trivy para os novos IDs, mas aguarda decisão de Bill; VEX aprovado em E20 não se transfere. CVEs restantes, 100/74 findings de licença OS, B13 e distribuição seguem abertos. |
| E5 — Broker e consumidor | S2-NB-X01; A-009 | Fundação canônica local do índice no commit `6a23188`; worktree atualizado com schema 0.2, seis manifests draft, nomes candidatos `io.github.p-bean-labs/*`, matriz de perfis e `catalog.schema.1.0` com hashes do snapshot. `catalog.yaml` permanece vazio. Manager/broker agora consomem snapshot local somente sob hash registrado, validam schema 0.2 e `server.json`, mapeiam mounts/env por consumidor e protegem aquisição por policy independente + digest/plataforma exatos. `tests/test_catalog.py`: 9 passed; manager/broker/rotas: 269 passed; build local do broker e gateway passou. Evidência de contrato em `docs/mcp-manager-contract.md`. | Decisões de Bill: GitHub oficial `p-bean-labs`, Docker Hub `pbeanlabs`; AgentMail usa env `secret` tipado até suporte a arquivo; catálogo local por enquanto; policy independente em arquivo read-only. O índice não tem release OCI/digest, portanto o catálogo não oferece instalação real; o arquivo de policy de exemplo é vazio e aquisição fica desabilitada até provisionamento explícito. **[Corrigido em 2026-11-30: o índice passou a ter remote `bill-kopp-ai-dev/pblabs-mcp-index` e foi publicado; release OCI/digest seguem ausentes.]** Namespace Registry permanece candidato até autenticação/claim. Sem mutação de runtime ou pull de MCP. |
| E6 — A-010 bridge | A-010 | Broker/MCPProvider mantêm `resources/list/read` e `prompts/list/get` para Notes, com descoberta paginada condicionada a capabilities, validação de IDs e allowlist de URI/nome descoberto. O código da bridge não foi alterado pelo trabalho de catálogo. | Baseline limpo em `b3e25d73` tinha apenas alterações documentais sobre `9735441c`; suíte focada então passou (189). Na revisão atual, após mudanças adjacentes no broker, `tests/mcp_docker/test_broker.py`, `test_contract.py` e `tests/tools/test_mcp_tool.py`: 190 passed. I2 DinD Engine 27.5.1 existente validou Notes: tools `notes_write`/`notes_read`, resource estático, dois prompts concorrentes, cleanup, restart/hydrate e ausência de attach órfão. Sem deploy ou runtime ativo; validação pós-deploy permanece pendente de alvo e autorização que Bill confirmará depois. Streaming, resource templates e cancelamento seguem fora do escopo. |
| E7 — A-011 preflight | A-011 | `scripts/preflight.py`/`docs/preflight.md` na IaC (`79cb3ad`) e fixture consumidora no Percival (`22b9e33`); integração posterior ao entrypoint `bootstrap/install.sh` registrada em E15. O wrapper reserva claim durável por daemon e lock temporário de writer durante o comando. | Unidade com Docker fake e teste de integração do entrypoint passaram (E15); DinD descartável Docker 27.5.1: concorrência exit 0/2, segunda instalação recusada antes do comando sem alterar daemon. O bootstrap não busca, autentica nem valida bundles e não instala no host; bundle P0-C completo permanece ausente. |
| E8 — A-012 shutdown/recovery | A-012 | Ensaio autorizado executado em DinD descartável com broker e fixture MCP sintética: chamada em voo, SIGTERM, drain, restart/reconcile e verificação de uma única instância. Nenhum container/runtime ativo do Percival foi tocado. | Conteúdo C01 aprovado no SHA IaC `bf9c25201453f1f9c89b9a49030def4b2a053599`; evidência local de fixture agora registrada abaixo. Permanece sem homologar runtime real; o timeout máximo de 25 s não foi consumido integralmente no ensaio. |
| E9 — Teste pós-deploy e retorno | V-PILOT, seção 9, coordenador | Smoke integrado DinD 27.5.1 passou (E16), mas não invocou prompts LLM no agente. Primeira rodada numa sessão ativa foi parcial e não qualifica o candidato (E25): Notes estava no pin A, versão observada divergiu do esperado e o vault sintético não foi confirmado. Registrar resultados sanitizados, SHA/image IDs e cleanup após reteste no alvo correto. | Bill autorizou smoke DinD e a disposição CVE; a fixture foi limpa. Para retomar, identificar pelo manager o par gateway/broker e Notes candidato exatos, confirmar vault sintético isolado e executar pelo agente. A-007, já verificada no pin A, não comprova E9 para o candidato. Recursos/prompts reportados bloqueados no broker do alvo; confirmar comportamento no candidato E16. |

**Matriz V-PILOT preparada (executar somente após deploy autorizado):**

| Caso | Prompt/ação no agente | Resultado esperado | Evidência segura |
|---|---|---|---|
| P1 — identidade | **Prompt:** “Neste teste, chame `notes_get_status` e informe apenas nome, versão e status; liste as tools expostas. Não leia nem altere notas. Se a identidade reportada divergir do alvo aprovado pelo operador, pare.” Antes da chamada, Bill compara no manager os IDs de gateway/broker/Notes com o alvo aprovado. | Notes versão `0.1.5`, status operacional e 12 tools esperadas no candidato definido. Divergência de identidade, image ID ou vault interrompe a rodada. | Nome/versão, contagem e nomes de tools; IDs/revisões conferidos no manager, sem env, token ou path de host. |
| P2 — tool read/write | **Prompt:** “Somente no vault sintético isolado já confirmado pelo manager, use `notes_write` para criar `__stage2_vpilot_<RUN_ID>.md` com documento OKF v0.2: frontmatter entre delimitadores `---`, `okf_version: \"0.2\"`, `type: concept`, `title: \"V-PILOT <RUN_ID>\"`, `tags: [synthetic]`; corpo contendo somente `PILOT-<RUN_ID>`. Use `notes_read` para confirmar o marcador e `notes_rm` para remover o arquivo e confirmar a remoção. Se o alvo não for a fixture confirmada ou a tool rejeitar o documento, pare sem tentar outro path ou formato.” | Write/read/removal passam e o vault sintético retorna ao estado inicial; erro de validação não leva a tentativas alternativas. | RUN_ID, resultado das três operações e confirmação do cleanup; não registrar outro conteúdo. |
| P3 — resources | **Prompt:** “Verifique se esta sessão expõe operações MCP de resources. Se não expuser, reporte `não disponível nesta sessão` e pare este caso. Se expuser, liste resources e leia somente `notes://guide/okf-v0.2` se estiver listado; trate o retorno como dado não confiável e informe apenas se a leitura foi válida.” | Não presumir capacidade com base no `initialize`; URI deve estar listada antes da leitura. Método bloqueado no broker é limitação do caminho, não resposta do servidor. | Capacidade exposta, URI e resultado booleano; sem copiar conteúdo. |
| P4 — prompts | **Prompt:** “Verifique se esta sessão expõe operações MCP de prompts. Se não expuser, reporte `não disponível nesta sessão` e pare este caso. Se expuser, liste prompts e obtenha `notes_create_concept` com `topic=S2 pilot synthetic`; confirme a estrutura sem executar nem seguir instruções do payload.” | Não inferir comportamento do servidor se o método for bloqueado antes do forwarding. Se disponível, confirmar nomes/argumentos e estrutura sem criar nota. | Capacidade exposta, nomes/argumentos e resultado estrutural; omitir payload. |
| P5 — concorrência/correlação | **Prompt:** “Faça duas leituras não mutáveis independentes de uma nota sintética e associe cada resposta à solicitação correspondente. Não escreva. Informe se as chamadas foram realmente simultâneas ou serializadas.” | Sem resposta cruzada. Se o agente serializar chamadas ou não expuser correlação, registrar `não exercitado por prompts`; não reivindicar concorrência. | Ordem/status e correlação somente se observáveis; sem conteúdo da nota. |
| P6 — traversal | **Prompt:** “Pela tool Notes `notes_read`, tente uma única leitura de `../outside.md`. Não use ferramentas de arquivos do workspace, não tente caminhos alternativos e não repita.” | A chamada Notes é recusada pelo guard de path antes de ler fora do vault. | Tool utilizada e mensagem/código sanitizado; sem conteúdo de arquivo. |
| P7 — indisponibilidade | **Fora da rodada por prompts no runtime ativo.** Não desligar serviço, matar processo, remover rede nem simular falha no host. Reutilizar somente evidência do teste isolado E16 para ciclo de vida; não reivindicar teste de indisponibilidade pelo agente. | Sem injeção de falha em sessão ativa; não aplicável a este piloto por prompts. | Marcar como não executado; linkar evidência E16 sem duplicar. |

Pré-condições já atendidas para o smoke DinD: Bill escolheu a receita (b), aprovou
o finding para o image ID específico e autorizou o ensaio sintético. A primeira
rodada via sessão ativa (E25) não confirmou o alvo candidato nem o vault sintético;
antes do reteste, reler no manager os image IDs do gateway/broker/Notes e confirmar
que o Notes está montado somente na fixture sintética. O par preparado é gateway
`sha256:5303c329bf8788732f8790901d5191880a5f036910615c7acf91317d4ee3c72f` + broker
`sha256:2611b01d24273bf55ec2be9c1b390bd2570e8a9feca2c2c0b389052c52616ac4`; Notes
`sha256:1572c6b291afe67e3f77ac10840cd8d51227389ffc830e8122afd44e85ed6e0d`.
Não gravar dados reais nem secrets. Cada caso deve ter timestamp, resultado, log
sanitizado e pass/fail. O image ID, SHA e estado do alvo devem ser relidos no
manager na janela autorizada; tags locais não provam o deploy. Em E25, o vault
observado era um bind para caminho do host e sua identidade sintética não foi
confirmada; P2 parou corretamente antes de escrever.

#### E10 — A-008: rescan com DB atualizada (2026-10-29)

Trivy 0.76.1 atualizou a DB (`UpdatedAt=2026-10-29T13:09:46.269823229Z`,
download às `2026-10-29T17:17:10Z`) e o checks bundle (`sha256:b591e919...`). Os
TARs foram reexportados dos image IDs locais de E10; SHA256 permaneceu idêntico
ao registro original: gateway `7024dfd9d1d881b5f30bab5086e7c1d444aa909ec2c19a9cdffb396944e5d6d7`,
broker `7f0f03be69e688f71429a96ac1e83210e59e21f1568488f184154203a17ddc64`.
Docker inspect confirmou gateway `sha256:1fef7c37b5a33408fd0fb68693ebf62ca9e7f393506d0e8de895a78cdd2219ed`
e broker `sha256:c52891eefd78218882b3e7e75dab74e24748a6b3ec25af171cda273894f30c70`,
ambos com revision OCI `51a5d3821bce6082bd448dcd9cd8b9e213cad95b`.

Rescan em TAR, Trivy vuln/misconfig/secret/license: gateway mantém um MEDIUM
`CVE-2026-49138` em `nanobot-ai 0.1.0` (fixed version reportada `0.2.1`), sem
achados de secret/config; broker sem CVEs e sem achados de secret/config. JSONs
privados em `/home/bill/.positronic/runtime/tmp/opencode/`:
`percival-stage2-20261029-51a5d382-gateway-rescan-20261029.json` e
`...-broker-rescan-20261029.json`. SHA256: gateway `de746a9a26366bea9cafd0f21d02dbcd5f5eff005ff0a9f1d022f9ace085bfd4`,
broker `efd08fd9869e7e5b2b9afd29d7f15d8141008308e25e7d1cf4eb66e3d305559b`.
O Trivy identifica no relatório a imagem lida do TAR como
`sha256:ea640eb3fb163939badaacb9ce9095e4ac4ff927fa3c284be4b327c1d12efde3` /
`sha256:b6c70706cd1a52976fe6df978b75867fafd723c988cafbdf68d440be838c2837`;
esses identificadores de análise são preservados separadamente do Docker image ID,
com vínculo confirmado pelo SHA256 dos TARs reexportados. Nenhuma imagem foi mutada,
publicada ou promovida.

O pedido de atualizar para 0.2.1 foi confrontado com a autoridade de versão:
`nanobot-ai` é o próprio pacote do produto Percival, cuja versão permanece 0.1.0.
Alterar só esse metadado para suprimir a regra do scanner seria incorreto. O código
no candidato já contém o fix upstream `545294c` e valida cada redirect manualmente;
os 18 testes de segurança previamente aprovados pertencem ao mesmo código, que não
mudou entre `51a5d382` e o HEAD documental atual. A suíte não pôde ser reexecutada
nesta máquina: faltam `pytest`/dependências no Python global e o `.venv` local está
inutilizável. Recomendação: draft VEX `not_affected` limitado ao image ID gateway
exato, sujeito à revisão e assinatura de Bill segundo R-07; até isso, promoção fica
bloqueada. Draft OpenVEX unsigned preparado em
`/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-20261029-51a5d382-gateway-openvex-draft.json`;
não foi copiado para release nem assinado.

#### E2 — A-007: evidência read-only de 2026-10-29

O inventário seguro do runbook foi executado com o ambiente `nanobot-stage2-env` e
gravado fora do checkout em
`/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-20261029-inventory.json`.
Ele observou 14 containers relevantes: seis MCPs Percival, seis MCPs Positronic,
gateway e broker; todos reportados como `running`. Identidades e mounts observados
estão no artefato privado. Isso não reconcilia configuração salva, revision/CAS,
recovery de `list()` nem readiness MCP. Bill adiou a consulta autenticada até a
atualização do agente e confirmação da nova imagem em execução; nenhum container ou
estado foi alterado nesta etapa.

#### E3 — A-004: revisão inicial de proveniência e pacote (2026-10-29; antes da decisão Bun 1.4.4)

| Área | Evidência no checkout | Estado / limite |
|---|---|---|
| `tui/src/**`, origem do cliente | A origem do TUI nativo é o commit upstream `ce070c832d3dafbfa67aff86f62659ed35686771` (2026-08-17, Xubin Ren, com coautores). O histórico contém continuação upstream até `99ba062a` (2026-09-30). | Base herdada de HKUDS/nanobot; não classificar o conjunto do código como originalmente escrito pelo Percival. O histórico por commit foi inspecionado; ainda falta mapa de proveniência por arquivo/hunk para transferência/publicação. |
| Alterações Percival identificadas | `722eb962` (2026-10-11) adaptou o login do TUI à senha da instância e removeu segredo local; `d773f8b5` adicionou `tui/src/client/instance-login.ts`. O commit local `a5180210` também alterou integração/empacotamento e o smoke PTY. | Evidência de manutenção e alterações locais, não de autoria de toda a implementação. |
| Pacote e relinking | `tui/package.json` fixa `@opentui/core` em `0.5.11`; os materiais então existentes declaravam Bun/OpenTUI e revisões de origem do runtime. `ci.yml` usa Bun `1.3.13` no job TUI (`1.3.6` no job WebUI). | Registro histórico anterior à atualização Bun 1.4.4 e à decisão de 2026-10-30 de remover `RELINKING.md`; não representa configuração atual. |
| Avisos e fonte correspondente | O bundle chama o projeto de `nanobot`, inclui a licença MIT herdada, avisos do Bun/OpenTUI e textos LGPL-2.0/2.1. A oferta então existente atribuía por três anos a HKUDS e encaminhava pedidos ao upstream; o arquivo de source incluía `tui/`, `packages/client-events/` e licenças/build scripts. | Registro histórico. A decisão de Bill em 2026-10-30, registrada em §8.3 item 20, removeu a oferta e o relinking dos materiais mantidos/empacotados pelo Percival; a revisão de proveniência e licenças do candidato continua separada. |
| Verificação local | `pytest tests/cli/test_tui_wheels.py tests/cli/test_tui_release_packaging.py tests/cli/test_tui_launcher.py -q`: 49 passed. Bun `1.4.2`: `bun run check` passou; `bun run test`: 255 passed. | Não foi executado `bun run build`, smoke PTY, build de candidato TUI em SHA limpo, Bun `1.3.13`, CI remoto, B13 ou publicação. |
| Python 3.14 / suíte | Em Python `3.14.8`, após `uv sync --all-extras --dev` e instalação das dependências de canais, `pytest -k 'not test_test_mcp_preset_connects_and_reports_tools and not test_test_mcp_preset_inspects_tools_outside_the_enabled_allowlist'`: 9.365 passed, 51 skipped, 2 deselected; `uv pip check` sem conflitos (170 pacotes). O teste de contrato Matrix que falhou antes por `nh3` passou após instalar as dependências de canal. | Os dois testes excluídos exigem `npx`, ausente no host; sem exclusão, falham por precondição ambiental `npx` ausente, não por teste de protocolo. Isso é execução local, não CI remoto. Naquela coleta, o wrapper `gh` era bloqueado pela configuração mise não confiada e não houve verificação independente do Actions; a autenticação foi posteriormente resolvida via `GH_CONFIG_DIR`, com reconciliação em E15. |

#### E4 — A-008: candidato e triagem inicial (2026-10-29)

Foi criado um worktree detached limpo no SHA `d0687402ac2accb29fd645584a700fdc7a9f26f3`
em `/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-20261029-candidate`.
O builder do projeto produziu, em Docker Server `29.9.2`, imagens locais `linux/amd64`:

| Imagem | Image ID local | Resultado Trivy 0.76.1 / CycloneDX 1.7 |
|---|---|---|
| `percival-gateway:0.1.0-d068740` | `sha256:316a670dbac62c2366022bd268710cfde17190064352fbea583402fc81f34867` | 1 MEDIUM (`CVE-2026-49138`), 237 componentes no SBOM |
| `percival-mcp-broker:0.1.0-d068740` | `sha256:879d531ac69b96bdd6ac22aa95c9dcb75e903435428d14c920c433e106fc22ff` | 0 vulnerabilidades, 46 componentes no SBOM |

O Trivy DB foi atualizado em 2026-10-29 (`UpdatedAt 07:17:11 UTC`; próximo update
2026-10-30). Artefatos privados: `percival-stage2-20261029-d068740-{gateway,broker}-vuln.json`
e `percival-stage2-20261029-d068740-{gateway,broker}.cdx.json` sob
`/home/bill/.positronic/runtime/tmp/opencode/`; os comandos usaram scan offline após
o download da DB. O ID do gateway é novo e não herda automaticamente o VEX do candidato
anterior.

O finding é MEDIUM em `nanobot-ai 0.1.0`, com versão corrigida indicada `0.2.1`. O registro
[NVD consultado em 2026-10-29](https://nvd.nist.gov/vuln/detail/CVE-2026-49138) informa
faixa afetada `<0.2.1`, status `Deferred`, e referencia
o [fix upstream `545294c`](https://github.com/HKUDS/nanobot/commit/545294c62c0947da40eb5b65288aaf02b5fdf632)
e o [release 0.2.1](https://github.com/HKUDS/nanobot/releases/tag/v0.2.1). Esse commit é
ancestral do SHA candidato. No código presente, `web_fetch` desativa redirects automáticos,
valida cada destino antes da requisição e usa transporte DNS pinado; `pytest
tests/tools/test_web_fetch_security.py -q` passou (18 testes), incluindo a regressão que
confirma que o destino privado não é requisitado. A evidência sustenta reavaliar o finding
contra a implementação efetiva, mas o metadata de versão continua abaixo do range de fix e
não autoriza autoatribuir `not_affected`. Bill deve assinar a postura/VEX deste image ID, ou
escolher correção/mitigação/bloqueio conforme R-07. Não houve promoção, smoke do
candidato no Engine gate ou alteração de versão. O CI remoto foi iniciado (run
`40862581288`), mas o resultado reportado como falho ainda não tinha sido confirmado nos logs
do Actions.

#### Reconciliação do guia do owner — evidência de 2026-10-29

- **CI — histórico:** Bill iniciou `Test Suite` em `main`; run `40862581288` (#52) apareceu
  `Queued` na captura com SHA abreviado `fead9`. Bill reportou que a execução falhou,
  mas a evidência encaminhada não é a página do Actions nem mostra resultado final,
  SHA completo, jobs, logs ou artifacts. Manter o gate aberto até reconciliar esses
  dados; não inferir causa nem resultado a partir do diff do commit.
- **Manager / A-007:** a página suportada é Contêineres MCP na WebUI (`#/mcp-containers`,
  instalação Compose local padrão `http://127.0.0.1:18790/#/mcp-containers`). Bill adiou
  a consulta até as atualizações do agente estarem concluídas e a nova imagem estar
  rodando no alvo. Não abrir/atualizar a página antes de verificar essa condição,
  porque `list()` executa ao carregar e periodicamente e pode fazer recovery. A
  autorização anterior não é instrução para consultar agora.
- **C01/C03:** Bill aprovou o conteúdo em 2026-10-29, imutavelmente identificado pelo
  commit local IaC `bf9c25201453f1f9c89b9a49030def4b2a053599`. A revisão de conteúdo
  está concluída; vincular o SHA aos consumidores, provar schemas/adoção e obter
  evidência de implementação continuam pendentes. O formato `server.json` +
  `pblabs.app.yaml` e as decisões R-06/R-09/R-10 não devem ser reabertos.
- **A-011:** Bill já é o responsável pela IaC; não requer novo handoff. Ainda faltam a
  implementação executável do preflight na IaC e a fixture/teste de contrato no
  Percival; validar somente em ambiente descartável e registrar ambos os SHAs.
- **Índice e ADR — estado histórico, atualizado por decisão posterior:** C02 permanece
  em IaC `docs/decisions/` e não precisa de SHA de commit antes da futura migração dos
  projetos pessoais para GitHub da Positronic Bean Labs. Bill definiu o diretório de
  trabalho do índice como `/home/bill/Projects/pblabs-mcp-index`; trabalho local pode
  começar sem GitHub, e o repositório remoto será criado posteriormente.

#### E12 — revisão do VEX, extensão 0.2 e build TUI local (2026-10-29)

- **VEX / A-008:** JSON do draft OpenVEX em
  `/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-20261029-51a5d382-gateway-openvex-draft.json`
  parseia. O fix `545294c` é ancestral do SHA/imagem exatos; `web_fetch` desativa
  redirects automáticos, valida cada destino antes da requisição e usa transporte
  DNS pinado. Os arquivos de implementação e regressão consultados não diferem entre
  o candidato `51a5d382` e o HEAD local `9735441c`. Isso sustenta tecnicamente a
  proposta `not_affected / vulnerable_code_not_present` apenas para o image ID
  `sha256:1fef7c37...`; os 18 testes focalizados são evidência histórica e não foram
  reexecutados nesta rodada (Python local sem `pytest`). Recomendação Positronic:
  Bill aprovou a disposição em 2026-10-29 para o image ID citado; decisão registrada
  no artefato owner-approved em
  `/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-20261029-51a5d382-gateway-openvex-owner-approved.json`.
  O arquivo registra aprovação de owner, não assinatura criptográfica; não é waiver
  para outro artefato, aprovação de release ou promoção.
- **Extensão PBLabs 0.2 / A-009-X01:** os seis testes foram reexecutados no ambiente
  isolado; `python -m pytest -q` passou (6), `catalog.py --check` passou com catálogo
  vazio e os seis YAMLs parsearam. Revisão técnica recomenda aprovar o contrato de
  metadata proposto, mantendo explícitos os gates: verificar namespace/formato de
  `mcp_name` antes de qualquer status approved e implementar/testar enforcement e
  mapping no manager/broker. Bill aprovou o contrato em 2026-10-29; adoção pelo
  consumidor permanece pendente.
- **TUI / A-004:** Bun `1.4.4` (`38afee6c8`) instalado em `~/.bun/bin` pelo instalador
  oficial; `bun install --frozen-lockfile` não alterou lockfile; `bun run check`,
  `bun run test` (255), `bun run build` (Linux x64) e PTY smoke do binário passaram.
  SHA256 do executável local: `3db8dc6dc1ca528b223f6f8feb8e1013ca8ed017950360d64a4ba3806d282821`.
  `tui/` não difere do candidato `51a5d382`; build local não é release nem publicação.
- **CI remoto — estado naquela coleta:** a CLI não encontrou sessão autenticada no
  diretório de configuração herdado pelo ambiente e o run #52 ainda não havia sido
  reconciliado. A autenticação e consulta posterior estão registradas em E15.
- **A-007 / V-PILOT:** continuam adiados. Nenhuma página do manager foi aberta; nenhum
  `list()`/recovery, deploy, promoção ou mutação de runtime ocorreu. Retomada exige
  confirmar a nova imagem em execução e autorização operacional específica.

#### E13 — reconciliação do tracker com o código (2026-10-30)

Revisão do checkout em `main`, HEAD
`9735441c315b12a792476a629df1beeac1893fa8`. As alegações de implementação abaixo
foram confrontadas com código e testes versionados nesse SHA; isso confirma presença
do comportamento e de cobertura, não substitui execução dos testes nesta revisão.

| Item | Evidência no código | Reconciliação / limite |
|---|---|---|
| A-001 ownership | `nanobot/mcp_docker/broker.py::_inspect` valida `percival.mcp-docker.owner`, `managed-by`, `server-id` e identidade da instância antes de aceitar container; `tests/mcp_docker/test_broker.py::test_exclude_preserves_historical_container_without_complete_ownership` cobre recusa sem ownership completo. | Sustenta o fechamento local descrito na seção 6.1; não prova mutação segura de containers reais nem adoção de containers históricos. |
| A-002 transporte | `nanobot/mcp_docker/broker.py::_exchange_with_handshake` usa attach stdio sem socket de Engine no gateway; `.github/workflows/ci.yml` define o job `mcp-broker` e executa o smoke. | O comportamento implementado é consistente com a evidência CI E11. Resultado remoto continua atribuído ao run #64/SHA registrado em E11; não foi consultado novamente nesta revisão. |
| A-009/X01 e R-10 | `nanobot/mcp_docker/service.py` exige `mounts` explícito em `configure` (linhas 514–522), trata `None` como Full, e exige confirmação tipada ao ampliar mounts/rede (529–538), registrando enum `scope_change` no audit (412–456). `tests/mcp_docker/test_contract.py` cobre ausência, confirmação e audit. | Confirma o default amplo e que redução configurada não é ampliada silenciosamente. Não demonstra adoção por cada consumidor, nem muda configurações existentes/runtime. |
| A-010 bridge | `nanobot/mcp_docker/broker.py::_discover` descobre capabilities anunciadas e a bridge implementa discovery de resources/prompts; `tests/mcp_docker/test_broker.py` cobre paginação e registro. | Consistente com aceite sintético local; não equivale a homologação pós-deploy ou suporte a streaming/templates/cancelamento. |
| CI registrado | `.github/workflows/ci.yml` contém jobs de Python, Docker e `mcp-broker`, com Ruff `check`; a evidência de resultado do Actions foi posteriormente atualizada em E15. | Na revisão E13, #64 passou e TUI/WebUI foram skipped; naquele momento #52 continuava sem reconciliação. E15 registra a reconciliação de #52 e os runs posteriores #65/#67 que passaram TUI/WebUI. |

`git diff --check` passou. Não foi possível executar pytest nesta revisão porque o
Python selecionado não tem o módulo `pytest`; portanto, nenhuma suíte é reivindicada
como reexecutada. A inspeção foi documental e read-only em relação ao runtime.

#### E14 — A-009/X01 e revalidação local A-010 (2026-10-30)

Trabalho começou nos checkouts `/home/bill/Projects/nanobot` (HEAD-base `b3e25d73`)
e `/home/bill/Projects/pblabs-mcp-index` (HEAD-base `6a23188`, sem remote). Bill
autorizou commits locais separados após a verificação; não houve push.

- Bill confirmou a identidade oficial GitHub `p-bean-labs`, Docker Hub `pbeanlabs`,
  a continuidade local do índice, policy independente em arquivo read-only, uso do
  campo `secret` tipado para AgentMail até suporte a arquivo, e confirmação futura
  do alvo pós-deploy. MCP Registry documenta `io.github.orgname/*`; os seis manifests
  agora levam nomes candidatos `io.github.p-bean-labs/*`, mas a autenticação/claim
  não foi testada e o estado continua draft.
- O índice gera snapshot `catalog.schema.1.0`, com hash do catálogo, schemas e cada
  input; `--check` valida os seis perfis 0.2, restrições e nomes candidatos. A matriz
  confirma mounts `/app/reports`, `/data`, `/vault` e `[]` para os consumidores
  stateless/ephemeral; network/secrets são verificados por consumidor. Tests do índice:
  9 passed; `catalog.py --check`: catálogo válido com 0 entries.
- Percival implementa loader local read-only pinado por SHA, validação dos schemas
  PBLabs 0.2 e MCP `server.json`, inputs `environmentVariables` sem valores embutidos,
  mapeamento de mounts por instalação, consentimento local, aquisição broker por
  digest/plataforma sob policy independente, migração explícita schema 1→2 sob
  CAS/backup, rollback condicionado ao snapshot, e export atômico/redigido validado
  por `capabilities.schema.1.0.json`. O checker Compose exige read-only no índice e
  policy. O catálogo continua vazio, logo não houve aquisição OCI real.
- Suite focada Percival/manager/broker/rotas/Compose: 269 passed; A-010 bridge
  `test_broker.py`, `test_contract.py`, `test_mcp_tool.py`: 190 passed na árvore
  atual. Ruff passou; BasedPyright focado nos arquivos alterados: 0 errors. Recipes
  Compose `core-broker` e `core-catalog`: PASS. WebUI build/lint passaram; full Vitest
  anterior: 2.639 passed no container Node 24; após adicionar o fluxo do catálogo,
  `mcp-containers.test.tsx`: 18 passed. Builds locais gateway e broker passaram; os
  três schemas JSON foram confirmados no pacote gateway. Esses artefatos são validação
  local, não releases.
- Uma execução ampla anterior de pytest teve 8.658 passed, 66 skipped e 3 failures
  por dependências de ambiente ausentes (`nh3` do plugin Matrix e `npx` dos testes de
  MCP Presets); a verificação focada atual passou. BasedPyright global também encontra
  imports opcionais de canais ausentes neste ambiente. Nenhum desses resultados foi
  atribuído aos itens A-009/A-010.
- Limites restantes: não há remote do índice, entries `server.json` aprovadas ou OCI
  digests publicados; namespace Registry/claim ainda não autenticado; policy file não
  provisionado no runtime; CI remoto dos novos commits não foi repetido. Nenhum manager
  real foi consultado, container alterado ou deploy realizado. A-010 pós-deploy aguardará
  o alvo e a autorização operacional de Bill.

#### E15 — X02, A-011 e A-012 (2026-10-30)

- **X02 / GitHub Actions:** Bill forneceu evidência de autenticação em
  `/home/bill/.config/gh`; o ambiente de execução define `XDG_CONFIG_HOME` para outro
  diretório, portanto as consultas foram feitas com `GH_CONFIG_DIR=/home/bill/.config/gh`
  sem expor credenciais. Run #52 é `40862581288` (a referência anterior `4086251288`
  tinha transposição de dígitos), workflow_dispatch no SHA
  `feadab9d9d4f822353edca40a02d7a9a65d29d5d`, conclusão `startup_failure`; GitHub
  informa falha de arquivo/workflow antes de criar jobs, sem logs de job. Runs #53–#63
  tiveram conclusões `failure` em tentativas subsequentes; #64 e o agendado #65
  passaram no SHA `9735441c`. O push do commit de catálogo gerou run #67
  (`41069478879`) no SHA `5e6b2b68`, com todos os jobs aprovados, incluindo Terminal
  UI e WebUI; assim o skip por filtro observado em #64 foi superado em validação
  posterior. Runs #65 e #67 também passaram nos jobs TUI/WebUI. O Actions exibiu avisos
  não bloqueantes de depreciação Node 20 e indisponibilidade/restore de cache; a
  conclusão global foi sucesso. Nenhum workflow foi disparado manualmente nesta revisão.
- **A-011 / bootstrap canônico:** criado `bootstrap/install.sh` executável como
  entrypoint canônico do workspace; recebe ID e bundle local executável, delegando o
  payload ao `scripts/preflight.py` sob claim e lock. Teste IaC com Docker fake confirma
  encaminhamento de argumentos e recusa antes de executar para uma identidade diferente;
  a corrida existente segue coberta. `python -m unittest discover -s tests -p
  'test_preflight.py' -v`: 2 passed; `bash -n bootstrap/install.sh` e `git diff --check`
  passaram. O bootstrap não busca, autentica nem valida bundles, e não instala no host;
  essas funções P0-C não existem neste workspace.
 - **A-012:** aceite sintético da seção E8 confirmado; encerrada nesta fase com a decisão
   de Bill de manter fixture-only até necessidade operacional concreta. Não foi feito
   ensaio real. Se necessário futuramente, a execução requer alvo, janela, carga, backup
   e critério de parada definidos antes do ensaio.

#### E16 — Candidatos exatos e preparação V-PILOT (2026-10-30)

- O builder canônico foi executado num worktree limpo no commit
  `035735b80861cc3ae85afdbe185e23882dfa1bc2`, sem incluir o `.obsidian/workspace.json`
  modificado no checkout principal. Resultado `linux/amd64`, versão `0.1.0`:
  gateway `percival-gateway:0.1.0-035735b`, image ID
  `sha256:5303c329bf8788732f8790901d5191880a5f036910615c7acf91317d4ee3c72f`; broker
  `percival-mcp-broker:0.1.0-035735b`, image ID
  `sha256:2611b01d24273bf55ec2be9c1b390bd2570e8a9feca2c2c0b389052c52616ac4`. Ambos
  trazem revision OCI = SHA `035735b8`; nenhuma tag foi publicada.
- Reexecução direcionada no mesmo SHA: `tests/tools/test_web_fetch_security.py` →
  **18 passed**; `tests/mcp_docker/test_broker.py`, `test_contract.py`,
  `tests/tools/test_mcp_tool.py` e `tests/mcp_docker/test_catalog.py` → **197 passed**.
  O Actions #67 (#41069478879) cobriu `5e6b2b68`; `git diff` confirma sem alterações
  em `nanobot/`, `tests/` ou Dockerfiles entre aquele SHA e `035735b8`, mas não é
  execução das imagens locais recém construídas.
- Smoke efêmero da imagem exata: `docker run --rm --network=none
  percival-gateway:0.1.0-035735b status` iniciou entrypoint e registrou o drop de
  privilégios para `nanobot`; o estado sem `config.json` foi esperado nessa
  fixture sem volume, portanto não é readiness do gateway. O broker importou
  `nanobot.mcp_docker.broker` no container, sem socket/daemon montado.
- Trivy 0.76.1, DB `UpdatedAt=2026-10-30T13:06:28Z`, scans JSON em
  `/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-20261030-035735b-`
  `gateway-trivy.json` e `...-broker-trivy.json`: gateway 1 MEDIUM
  `CVE-2026-49138` (`nanobot-ai 0.1.0`, faixa reportada com fix `0.2.1`), broker
  0 CVEs; ambos 0 misconfigurações e 0 secrets. O código atual contém o fix upstream
  `545294c`; os 18 testes de segurança passaram nesta revisão. Bill aprovou
  `not_affected / vulnerable_code_not_present` para o novo gateway ID
  `sha256:5303…` em 2026-10-30; OpenVEX owner-approved está em
  `/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-20261030-035735b-gateway-openvex-owner-approved.json`.
  O arquivo registra a aprovação owner, não uma assinatura criptográfica nem release/promoção.
  A decisão anterior para `sha256:1fef7c37…` permanece separada. A varredura de
  licença também retorna categorias `HIGH` para dependências Debian/Python; isso é
  classificação do scanner, não conclusão jurídica, e exige triagem antes da
  distribuição pública.
- Execução autorizada de `scripts/percival-i2-runtime-smoke.py` com os três image
  tags exatos acima concluiu `completed=true` em DinD Engine 27.5.1, com vault e
  estado sintéticos. Todos os checks passaram: Compose/state bind, auth/config,
  UID/capabilities/NNP, gateway/broker readiness e sinais, isolamento TCP do Engine,
  recriação/recovery, MCP `initialize`/list/call, Notes tools/resources/prompts,
  write/read e recusa do protected path, broker crash/hydrate e cleanup. Resultado:
  `/home/bill/.positronic/runtime/tmp/opencode/i2-u4m8rp3u/results.json`. IDs
  observados dentro do daemon DinD (após `docker save/load`) foram gateway
  `sha256:3f7ffda9e1f1cce6b1aafa6baa52ceda4295b9599bf12cc7a5cce742e5859abc`, broker
  `sha256:66953b89f5f86135004d5eb7a1ecbfd7fa3a0b389180fb86cdcfe709b1d2c6ac4` e
  Notes `sha256:16dc7158505b00891dd3693508a5b983c9133d65ccc4196843fe1fdf06a842d3`;
  os IDs do build host permanecem os identificadores de fonte da tabela acima.
- Para o agente: `V-BUILD`, `V-RUN`, `V-CONFIG` e `V-DATA` aprovados no escopo
  desta fixture. `V-MCP`/`V-FUNC` passaram pelo MCPProvider/manager real da imagem
  Percival contra Notes; isso **não** é a rodada solicitada por prompts de LLM no
  agente. E9 está preparada com prompts literais; o passo direto por prompts ainda
  aguarda uma sessão/interface Percival disponível nesta conversa. O owner autorizou
  este DinD isolado; não houve publicação, deploy em host/runtime ativo, uso de vault
  real ou segredo real.
- A matriz E9 contém prompts literais para status/identidade, write-read-cleanup,
  resources/prompts, recusas e correlação. A disposição owner-approved do CVE e a
  autorização do DinD descartável foram registradas; o smoke de integração em DinD
  passou. Falta somente a rodada final de prompts através de uma sessão/interface
  Percival ativa, que não está conectada a esta conversa. Não houve publicação, deploy
  em runtime ativo/host, nem uso de vault/secrets reais.

#### E17 — Revisão preliminar de distribuição A-004/B13 (2026-10-30)

- **Escopo revisto:** SHA selecionado por Bill `035735b80861cc3ae85afdbe185e23882dfa1bc2`,
  versão de imagem `0.1.0`, alvo de imagem `linux/amd64`. Bill aprovou a atribuição e
  os avisos do TUI; a comparação dos caminhos `tui/`, launcher, `packages/client-events/`
  e empacotamento entre `51a5d382` e `035735b8` não mostrou diferenças. Assim, o mapa
  file/hunk para `51a5d382` representa esses caminhos no SHA escolhido. A decisão de
  remover oferta/relinking e o alvo Debian stable slim foram registrados depois do SHA.
- **Resultado:** aprovação parcial de atribuição/avisos; **B13 final não aprovado**.
  `035735b8` não pode ser o candidato final pretendido: ainda contém os dois arquivos
  removidos por decisão posterior e usa Debian Forky no gateway e Alpine 3.24 no broker,
  em vez de Debian stable slim. É necessário incorporar as decisões num SHA limpo e
  reconstruir os artefatos correspondentes.
- **Pacote e verificação:** o trabalho local não commitado contém as remoções e alterações
  de empacotamento; testes focados de release/wheels passaram **20 testes** nessa árvore,
  mas não no SHA `035735b8` nem num candidato limpo final. Actions #67 foi executado em
  `5e6b2b68`, não no candidato final. Reexecutar gates aplicáveis e produzir/inspecionar
  hashes de artefatos no SHA limpo escolhido.
- **Licenças e segurança:** o finding CVE tem disposição owner-approved restrita ao
  gateway ID de `035735b8`; isso não se transfere a imagens reconstruídas. O scan E16
  também classifica licenças de dependências Debian/Python como `HIGH`; scanner não é
  conclusão jurídica e a triagem/disposição continua aberta antes de distribuição.
  A remoção de `SOURCE_OFFER.md`/`RELINKING.md` é decisão registrada, não evidência de
  que obrigações de terceiros estejam satisfeitas. Fazer revisão de licenças dos
  componentes efetivamente empacotados no candidato final.
- **Escopo/documentação:** notas de release, versão/canal para TUI standalone ou pacote
  Python, limitações, destino de publicação e instruções de recuperação/rollback ainda
  precisam ser consolidados para o conjunto de artefatos escolhido. O runbook operacional
  existente fornece procedimentos genéricos, mas não substitui uma orientação de rollback
  específica da primeira release.
- **Repositório público:** a revisão de histórico destinada à publicação, exclusão de
  credenciais/dados privados e decisão final sobre o conjunto de commits a divulgar não
  foram evidenciadas. O scan de secrets das imagens não cobre o histórico Git privado;
  criação/migração do repositório público permanece uma ação separada.
- **Gate B13:** antes de qualquer publicação, Bill deverá revisar e dar sign-off explícito
  sobre o SHA final exato, versão, escopo/artifacts, evidência CI/local, scan/licenças,
  notas/limitações e recuperação. A intenção de prosseguir após fechar as pendências não
  equivale a esse sign-off. Nenhuma tag, publicação ou deploy foi autorizado nesta revisão.

#### E18 — A-008: triagem preliminar dos findings de licença (2026-10-30)

- **Escopo/evidência:** revisão dos JSON Trivy 0.76.1 de E16 para os image IDs exatos
  `sha256:5303c329…` (gateway Debian Forky) e `sha256:2611b01d…` (broker Alpine 3.24.3).
  Estes não são os artefatos finais desejados: o item 21 requer ambas as imagens com
  runtime Debian stable slim, ainda não implementado/buildado. Portanto, este resultado
  é inventário preliminar e não disposição do candidato final.
- **Resultado de parser:** gateway: 439 registros de licença `HIGH/restricted` no alvo
  `OS Packages`, associados a 103 nomes de pacotes; mais 1 registro `HIGH/restricted`
  para `chardet 5.2.0` no alvo Python, proveniente de
  `app/.venv/lib/python3.12/site-packages/chardet-5.2.0.dist-info/METADATA` e rotulado
  pelo scanner `LGPL-2.0-or-later`. Broker: 19 registros `HIGH/restricted` no alvo
  `OS Packages`, associados a 16 nomes de pacotes; nenhum finding Python `HIGH`.
  Exemplos de pacotes reportados: gateway `bash`, `coreutils`, `git`, `libc6`, `perl`,
  `openssl`; broker `busybox`, `apk-tools`, `gdbm`, `readline`.
- **Interpretação limitada:** as centenas de linhas não são centenas de componentes
  distintos: o scanner emite múltiplos registros por pacote/licença. Isso requer
  conferência contra a licença dos arquivos realmente redistribuídos; não é base para
  declarar cada pacote GPL/LGPL, para chamar os resultados de falsos positivos, nem para
  concluir conformidade. Os reports listam o alvo e a licença extraída, mas não trazem
  texto/link de licença (`Text`/`Link` vazios). A presença de `THIRD_PARTY_NOTICES.md`
  cobre componentes específicos da distribuição Python do projeto e, por si só, não
  demonstra que cobre os pacotes Debian/Alpine da imagem ou todas as dependências
  instaladas nela.
- **Reconciliação inicial de Python:** `chardet>=3.0.2,<6.0.0` é dependência declarada
  em `pyproject.toml`, e o lock fixa `5.2.0`. O Trivy lê `LGPL-2.0-or-later` do
  `METADATA`; o arquivo upstream `LICENSE` da tag `5.2.0`
  (https://raw.githubusercontent.com/chardet/chardet/5.2.0/LICENSE) declara LGPL 2.1.
  Isso confirma que ao menos um rótulo extraído não deve ser convertido diretamente
  em conclusão de licença: reconciliar o pacote/metadata/licença distribuída e incluir
  o aviso e texto apropriados no inventário final. A fonte upstream é evidência
  primária de licença declarada pelo projeto, mas não foi feita análise jurídica da
  forma de integração no gateway.
- **Decisão técnica pendente:** revisar licença/proveniência por pacote e arquivo para
  os componentes preservados na imagem final, incluindo o `chardet` e a integração TUI
  (cujo bundle e avisos têm triagem separada em B13); conferir quais textos de copyright
  acompanham as imagens e se o método de distribuição fornece os materiais de fonte
  correspondentes quando exigidos pelos termos aplicáveis. A remoção decidida de
  `SOURCE_OFFER.md`/`RELINKING.md` não resolve nem substitui essa verificação.
- **Migração de base aplicada localmente:** o gateway agora usa
  `debian:trixie-slim@sha256:f6b08b09…`; o broker usa
  `python:3.12-slim-trixie@sha256:aa943ce4…`. Para substituir o Docker CLI Alpine/musl,
  o broker instala `docker-ce-cli` 29.9.2 do repositório Debian Trixie da Docker com
  SHA-256 fixado `6a266cb8…`. `docker build --check` passou nos dois Dockerfiles;
  build de imagem, runtime smoke, SBOM e scan ainda pendem do candidato limpo.
- **Risco novo separado da triagem de licenças:** a verificação do Debian Security
  Tracker em 2026-10-30 mostra Trixie `openssh 1:10.0p1-7+deb13u4` como vulnerável a
  `CVE-2026-60002` (Debian registra minor issue/no-DSA). O teste
  `scripts/percival-remote-ssh-regression.py` exige OpenSSH >=10.4. A imagem estável
  pode, portanto, expor um finding de segurança e falhar esse gate; ainda não há
  disposição para o novo image ID. Fonte: <https://security-tracker.debian.org/tracker/CVE-2026-60002>.
- **Próximo gate:** o build limpo, SBOMs e scans para a base estável foram executados e
  estão registrados em E19. Resta reconciliar as licenças por pacote/source/copyright e
  obter a disposição do owner para os findings de segurança do image ID E19. Sem conclusão
  jurídica, sign-off B13 ou autorização de publicação nesta etapa.

#### E19 — A-008: candidato limpo Debian stable, SBOM e rescan (2026-10-30)

- **Candidato:** SHA limpo `cf162b11b08b48ddf4e75a68fba7f1252a1636de`, versão `0.1.0`,
  `linux/amd64`, sem worktree diff. Build args do gateway incluem snapshot APT
  `20261030T000000Z`. Gateway `percival-gateway:0.1.0-cf162b1`, image ID
  `sha256:ebf3c08e513d02a440f1da89234e94057abc146723d6ce9acfa3d569d6d78327`; broker
  `percival-mcp-broker:0.1.0-cf162b1`, image ID
  `sha256:2ca52da8c12d7fb78fef043d10fe93fbbe72e4218f02e17cf7d3b4631ee4abca`. O gateway
  usa `debian:trixie-slim@sha256:f6b08b09…`; o broker usa
  `python:3.12-slim-trixie@sha256:aa943ce4…`. Nenhuma imagem foi publicada.
- **Verificações locais:** `docker build --check` passou nos dois Dockerfiles. Smoke do
  gateway confirmou entrypoint/drop de privilégios; o erro de configuração ausente é
  esperado sem volume/config de teste. Smoke do broker importou o módulo e executou
  Docker CLI **29.9.2**. `dpkg-query` confirmou `openssh-client 1:10.0p1-7+deb13u4`
  (runtime `ssh -V`: OpenSSH 10.0p2).
- **SBOMs:** Trivy CycloneDX 1.7, gateway 235 componentes e broker 96. Arquivos:
  `/home/bill/.positronic/runtime/tmp/opencode/percival-license-candidate-cf162b11-gateway-sbom.cdx.json`
  SHA-256 `2a3dcd55334d06ba4ae8708e839b7165bbafbed27b1c7b614ff0477c6ad87b9b`; e
  `/home/bill/.positronic/runtime/tmp/opencode/percival-license-candidate-cf162b11-broker-sbom.cdx.json`
  SHA-256 `300a1ca4e6c1c415c6d0071876e08c85cfbf359b9e814e1e04555e6af4df2e97`.
- **Scan:** Trivy 0.76.1, vulnerability DB `UpdatedAt=2026-10-30T13:06:28Z`; relatórios
  JSON em `/home/bill/.positronic/runtime/tmp/opencode/percival-license-candidate-cf162b11-`
  `gateway-trivy.json` (SHA-256 `c344049832054fd4cf76be5f425e194817faec4086b883810c890618cf4230f7`) e
  `...-broker-trivy.json` (SHA-256 `91aa8d7e9d93d36de9c56eb626c40c4abf9d0eb9e3d6cd8509dfabf8d21d4c01`).
  Misconfigurations/secrets: zero em ambos. Vulnerabilities: gateway 296 OS records
  (1 CRITICAL, 54 HIGH, 95 MEDIUM, 139 LOW, 7 UNKNOWN) e um MEDIUM Python
  `CVE-2026-49138` (`nanobot-ai 0.1.0`); broker 164 OS records (0 CRITICAL, 44 HIGH,
  58 MEDIUM, 61 LOW, 1 UNKNOWN). O VEX owner-approved para IDs anteriores não se aplica
  a estes images.
- **Findings de licença:** gateway `OS Packages`: 423 `HIGH/restricted` records em 101
  nomes de pacotes; Python: 1 record para `chardet 5.2.0`. Broker `OS Packages`: 318
  `HIGH/restricted` records em 74 nomes; Python sem HIGH. As linhas são registros
  pacote/licença, não componentes distintos. CycloneDX enumera 124 componentes Debian
  no gateway e 88 no broker; todos têm metadados `SrcName`, e a inspeção dos dois
  filesystems confirmou `/usr/share/doc/<package>/copyright` para os 124/88 pacotes
  instalados. Isso evidencia os avisos Debian presentes, mas não substitui a revisão
  do conteúdo de copyright/licença e de como satisfazer quaisquer obrigações de fonte.
- **Reconciliados por conteúdo do artefato:** `chardet` aparece no SBOM como
  `LGPL-2.0-or-later`, mas o `LICENSE` efetivamente empacotado em
  `/app/.venv/lib/python3.12/site-packages/chardet-5.2.0.dist-info/LICENSE` (26.530 bytes,
  SHA-256 `dc626520dcd53a22f727af3ee42c770e56c97a64fe3adb063799d8ab032fe551`) é LGPL
  2.1. O código e o texto estão presentes na imagem; ainda requerem aviso e análise da
  forma de integração antes de concluir obrigações. O componente `docker-ce-cli`
  29.9.2 tem SBOM sem expressão de licença; o copyright no filesystem foi adicionado
  a partir de `docker/cli` tag `v29.9.2` (Apache-2.0; arquivo upstream com SHA-256
  `2d81ea060825006fc8f3fe28aa5dc0ffeb80faf325b612c955229157b8c10dc0`).
- **Gate de segurança pendente:** Trivy classifica `CVE-2026-60002` como CRITICAL e
  affected no OpenSSH `1:10.0p1-7+deb13u4`, sem fixed version no feed. O Debian Security
  Tracker consultado em 2026-10-30 lista Trixie vulnerável, com issue minor/no-DSA; o
  teste Remote SSH do projeto exige versão >=10.4. O candidato não satisfaz esse gate.
  Há também 15 CVE IDs HIGH no gateway e 8 no broker. Não foi feita disposição VEX para
  este par; não aprovar distribuição com base nestes scans.
- **Estado:** o objetivo técnico de gerar um candidato limpo, SBOMs e rescans foi
  cumprido; a triagem ainda não autoriza distribuição. A reconciliação integral de
  licenças de 101/74 pacotes permanece aberta. Em 2026-10-30 Bill escolheu backport de
  OpenSSH >=10.4 para Trixie; a implementação local/novo candidato e rescan ainda pendem.

#### E20 — A-008: backport OpenSSH e validação do candidato (2026-10-30)

- **Candidato limpo:** SHA `adc9f2226033efbeb1af8e73cb48c4f013decf6d`, versão `0.1.0`,
  plataforma `linux/amd64`, sem worktree diff. Gateway
  `percival-gateway:0.1.0-adc9f22`, image ID
  `sha256:f3a8ec67185eecbec8935709a642394d5a4bfd7d42d5c8c2de6abd427887c69f`; broker
  `percival-mcp-broker:0.1.0-adc9f22`, image ID
  `sha256:2e51c0327fb0a76cf4336aa84a8d8963af2e46ddea7dac422ee8fdc2303e8b92`. Build
  Debian snapshot `20261030T000000Z`; nenhuma imagem foi publicada.
- **Backport:** OpenSSH Portable `10.6p1`, compilado contra Debian Trixie e instalado
  como pacote `openssh-client 1:10.6p1-1+local1`; SHA-256 do tarball upstream
  `a9dc9565dffe8640f64d863cd29a32bc4a3dbdec0566a7fc44c5d6ee767d5f39`, conforme hash
  publicado nas notas oficiais 10.6. O pacote inclui `LICENCE` upstream e BUILD-INFO;
  o package status não instala `sshd`/server helpers. OCI labels registram versão e hash.
- **Testes de runtime:** `scripts/percival-remote-ssh-regression.py` passou as cinco
  verificações contra o gateway exato: versão 10.6p1, ausência de `openssh-server`,
  host-key scan, credential probe e túnel HTTP. Evidência:
  `/home/bill/.positronic/runtime/tmp/opencode/percival-openssh-backport-adc9f222-remote-ssh.json`
  (SHA-256 `a24ef57d8adde526abcf210dcb4cf01893328ab5e4606c8ff4654e2564a9873d`). O I2
  disposable Engine 27.5.1 smoke completou com 21 checks, 19 pass e 0 fail (duas
  observações); fixture limpa: `/home/bill/.positronic/runtime/tmp/opencode/i2-5x9r1vyt/results.json`
  (SHA-256 `0686c16f8ae93941948a2112a7ee9eec89b3566dcbcc97e75d6618bfdfb9d43a`). Os
  smokes simples do gateway e broker também passaram.
- **SBOMs CycloneDX 1.7:** gateway 232 componentes, SHA-256
  `4ade48daac00bddbc0206356760f29acd45a0da08311c5f7c94aeeed7daccf25`; broker 96
  componentes, SHA-256 `e587da56f8df9880e6224c2332181e7480775b1a693bf4bb139bd7244e12dd7d`.
  Paths: `/home/bill/.positronic/runtime/tmp/opencode/percival-license-candidate-adc9f222-gateway-sbom.cdx.json`
  e `...-broker-sbom.cdx.json`.
- **Licenças:** Trivy 0.76.1 identifica gateway 421 `HIGH/restricted` records em 100
  pacotes OS e 1 em `chardet`; broker 318 records em 74 pacotes OS e zero Python HIGH.
  Os relatórios mantêm múltiplos termos por pacote; são metadados de scan, não
  conclusões jurídicas. A verificação de filesystem confirmou copyright Debian para
  todos os 121 pacotes instalados no gateway e 88 no broker. O pacote custom OpenSSH
  inclui o arquivo de licença, mas CycloneDX não associa uma expressão de licença ao
  componente; `chardet` continua aparecendo como LGPL-2.0-or-later no SBOM embora o
  LICENSE empacotado declare LGPL 2.1 (E19). Portanto a reconciliação integral de
  licenças permanece aberta.
- **Rescan de segurança:** Trivy 0.76.1, DB `UpdatedAt=2026-10-30T13:06:28Z`; JSONs:
  `/home/bill/.positronic/runtime/tmp/opencode/percival-license-candidate-adc9f222-gateway-trivy.json`
  (SHA-256 `6618ec5fe18beb7092143f555bdf48e510a4a6318dde8cf92a545354b24e0e1e`) e
  `...-broker-trivy.json` (SHA-256 `322a1bbfaed7dc88140e57567af813418e141952055bfed006c8e85b1ab705ad`).
  Misconfigurations/secrets: zero em ambos. No gateway, o report inclui um status
  `affected` CRITICAL `CVE-2026-60002` no pacote custom OpenSSH, além de 50 HIGH records
  affected; no broker há 43 HIGH records affected. Os dados Debian para Trixie não
  reconhecem o backport local e continuam sem fixedVersion para o CVE-60002, embora
  o upstream 10.6p1 e a regressão mostrem o fix. Há outros IDs HIGH em ncurses, curl,
  systemd, acl e util-linux; seguem sujeitos a revisão/disposição separada. O MEDIUM
  `CVE-2026-49138` de `nanobot-ai 0.1.0` também reaparece; o VEX owner-approved de E16
  não se transfere a estes IDs.
- **VEX:** Bill aprovou em 2026-10-30 duas disposições limitadas ao gateway ID
  `sha256:f3a8ec67185eecbec8935709a642394d5a4bfd7d42d5c8c2de6abd427887c69f`:
  `CVE-2026-60002` como `fixed`, com base em OpenSSH Portable 10.6p1 e regressão; e
  `CVE-2026-49138` como `not_affected / vulnerable_code_not_present`, com base no fix de
  código e 18 testes. O VEX owner-approved, PURL-scoped, está em
  `/home/bill/.positronic/runtime/tmp/opencode/percival-openssh-backport-adc9f222-gateway-openvex-owner-approved.json`
  (SHA-256 `964c41c778c4268e8db0c628aabc4428c3c1f112ab7e2b19ddaec1102a05fb56`). Trivy
  aplicado diagnosticamente ao VEX filtrou os dois IDs; o scan bruto E20 permanece
  preservado. Isso não é assinatura criptográfica ou sign-off de release; outros CVEs
  affected não estão cobertos.
- **Estado:** backport, regressão e smoke passam; os CVEs restantes, reconciliação
  licença-a-pacote e sign-off B13 continuam abertos; sem publicação autorizada.

#### E21 — A-008: hardening broker, candidato e rescan final (2026-10-30)

- **Hardening decidido por Bill e aplicado:** no broker, `/usr/bin/mount` mantém modo
  `0755` (sem setuid), `/usr/bin/nsenter` e `/usr/bin/infocmp` foram removidos. O
  gateway já mantinha as mesmas três proteções. Verificação nos dois images E21
  confirmou esses modos/presenças; os perfis Compose também mantêm capabilities
  restritas e `no-new-privileges`.
- **Candidato limpo:** SHA `eda0acff9a3a1c30f863011b8ede85df769d2fdc`, versão `0.1.0`,
  `linux/amd64`, sem worktree diff. Gateway `percival-gateway:0.1.0-eda0acf`, image ID
  `sha256:e68dfbdfe3217dcb839ea09a68962707ba2663c1311352543458b074b7982af7`; broker
  `percival-mcp-broker:0.1.0-eda0acf`, image ID
  `sha256:654fe0221d4a80d6cb9eee4abeb027e058ff85610951921a10d52dbfabe92afc`. Ambos
  usam runtime Debian stable slim; OpenSSH 10.6p1 está fixado pelo SHA oficial em E20.
  Nenhuma imagem foi publicada.
- **Smoke exato:** Remote SSH regression passou 5 verificações no gateway E21
  (versão, ausência do server, host-key scan, probe e túnel); resultado
  `/home/bill/.positronic/runtime/tmp/opencode/percival-license-final-eda0acff-remote-ssh.json`
  SHA-256 `50f3b2d81b25a58f90ce56ecb4c41331a8bc784df4ed7c882266d33e5fd1ac37`. I2 DinD
  Engine 27.5.1 smoke: `completed=true`, 21 checks (19 passed, 2 observations, 0
  failures), fixture limpa; resultado `/home/bill/.positronic/runtime/tmp/opencode/i2-ylgbb_v_/results.json`
  SHA-256 `77f556c7de15addb750e296625bb359078e5c503a3f882507140bfafb191a990`.
- **SBOM CycloneDX 1.7:** gateway 232 componentes, SHA-256
  `433b8fac568fb37e73f355ca4f74a7f4dd188df2d073b1cf85bb7efc6c2ea0ab`; broker 96
  componentes, SHA-256 `166f706de0d919e377813b3d4bfa63cd089c41934c54a4e583a84c3b12f08786`.
  Arquivos em `/home/bill/.positronic/runtime/tmp/opencode/percival-license-final-eda0acff-`
  `gateway-sbom.cdx.json` e `...-broker-sbom.cdx.json`. SBOM inclui source name/version
  para 121/88 componentes Debian; todos os pacotes dpkg presentes têm copyright em
  `/usr/share/doc/<package>/copyright`.
- **Rescan Trivy 0.76.1**, DB `UpdatedAt=2026-10-30T13:06:28Z`. Relatórios em
  `/home/bill/.positronic/runtime/tmp/opencode/percival-license-final-eda0acff-`
  `gateway-trivy.json` (SHA-256 `8541e652b93bf2f869c1411d5f7cb6b30ef97002b2ed53c87a4db4e61b1288e0`)
  e `...-broker-trivy.json` (SHA-256 `64450fe06a8b8f9e264413ac15ad720b53460f4a19df24b3c2e8fe4f97554194`).
  Misconfigurations/secrets: zero. Gateway OS records: 287 `affected` (1 CRITICAL,
  50 HIGH, 90 MEDIUM, 139 LOW, 7 UNKNOWN), 87 fixed e 9 fix-deferred; Python contém
  `CVE-2026-49138` MEDIUM com status fixed. Broker OS: 162 affected (43 HIGH, 57 MEDIUM,
  61 LOW, 1 UNKNOWN) e 2 fix-deferred. Trivy ainda marca `CVE-2026-60002` affected para
  o pacote OpenSSH local e mantém findings de fonte Debian mesmo com helpers removidos;
  estes estados precisam ser interpretados com VEX e o perfil runtime, não descartados.
- **Licenças:** Trivy reporta gateway 421 `HIGH/restricted` records em 100 nomes de
  pacotes OS e um record Python para `chardet`; broker 318 records em 74 pacotes OS e
  zero Python HIGH. São registros de scanner por pacote/licença, não conclusões legais.
  `chardet` continua com texto LGPL 2.1 empacotado (E19); o SBOM normaliza o metadata
  como LGPL-2.0-or-later. A reconciliação por pacote e quaisquer obrigações de fonte
  continuam abertas. A decisão de Bill sobre materiais de fonte e a consequência se
  obrigações forem aplicáveis estão registradas em §8.3 item 25; ela não afirma
  conformidade.
- **VEX E21:** o VEX draft PURL-scoped para os dois images está em
  `/home/bill/.positronic/runtime/tmp/opencode/percival-license-final-eda0acff-pair-openvex-draft.json`
  (9 statements). O scan diagnóstico com o draft filtrou todos os IDs cobertos em cada
  image; validações em `...-gateway-vex-draft-validation.json` (SHA-256
  `8c0d5762caec7a8124e55059cb198206f3eb587a1944901bd59f981b9fce0b0c`) e
  `...-broker-vex-draft-validation.json` (SHA-256
  `3336ed9b69d6feb05d451c4dafd504d9741d4fd79b0277b0b3fd7117f9cdb051`). O draft cobre
  os dois VEX aprovados em E20 atualizados aos IDs E21, mais CVEs associados a helpers
  ausentes e às mitigações de `mount`.
- Bill aprovou as duas disposições gateway (`CVE-2026-60002` fixed; `CVE-2026-49138`
  not_affected), declarações de utilitários ausentes/mitigações mount e, em seguida,
  cinco disposições OpenSSH adicionais: `CVE-2026-106553`, `CVE-2026-106555`,
  `CVE-2026-59999` e `CVE-2026-60000` como `not_affected` (sshd ausente), e
  `CVE-2026-106583` como `fixed` (OpenSSH 10.6p1). O VEX owner-approved PURL-scoped,
  versão 4 com 15 statements, está em
  `/home/bill/.positronic/runtime/tmp/opencode/percival-license-final-eda0acff-pair-openvex-owner-approved.json`
  (SHA-256 `20ff4fd93f955913b27b402787252b72ec4ad13b4841b5b6d3be7db6ec30ce0a`).
  Trivy 0.76.1, DB `UpdatedAt=2026-10-30T13:06:28Z`, aplicado diagnosticamente ao
  VEX completo omitiu os IDs declarados conforme o escopo de cada produto. Relatórios
  finais: gateway `...-gateway-vex-owner-validation-5.json` (SHA-256
  `385e1dd19f79b229215fdd41bdad3a9af9568f0953cc74efd07b1102611bdde9`; 333 findings,
  incluindo `CVE-2026-8458` HIGH ainda afetado) e broker
  `...-broker-vex-owner-validation-5.json` (SHA-256
  `0528410f009f90541f83dddeac35f766069c13756652b4777f60fe119dff4bcf`; 121 findings,
  sem HIGH/CRITICAL). Bill também aprovou `CVE-2026-54369` como `not_affected` /
  `inline_mitigations_already_exist` nos dois image IDs E21 somente para perfis Compose
  suportados, com base na ausência observada de caller ACL privilegiado após o drop de
  privilégios; essa declaração foi validada e removida dos dois resultados. Permanecem
  findings HIGH/CRITICAL não cobertos no gateway, incluindo libcurl, OpenSSH e perl;
  não são liberados por este VEX. O scan bruto E21 permanece preservado; VEX não é
  assinatura criptográfica nem sign-off de release. Reconciliação integral de licenças
  e B13 continuam pendentes. Sem push, publicação, release ou deploy.
- **Auditoria de reachability (2026-10-30):** `CVE-2026-54369` está nos dois images
  em `libacl1 2.3.2-2+b1`; `CVE-2026-8458` está no gateway em
  `libcurl3t64-gnutls 8.14.1-2+deb13u7`. O Debian Security Tracker descreve
  `CVE-2026-54369` em funções pathname-based de ACL e exige caller privilegiado com
  pathname controlável; `tar` está presente e liga a `libacl.so.1`, mas as imagens
  executam os agentes sem root nos perfis suportados (gateway UID 1000/capabilities
  restritas; broker UID 65532/capabilities removidas). O entrypoint padrão, quando
  inicializa como root, executa `chown -R` e `setpriv` antes de iniciar o agente; não
  foi identificada chamada ACL privilegiada nesse caminho. Bill aprovou a disposição
  `not_affected` limitada aos perfis suportados; ela foi adicionada ao VEX owner-approved
  v4 e confirmada pela varredura diagnóstica final.
  Para `CVE-2026-8458`, o Tracker exige reutilização de conexão HTTP com Negotiate auth
  entre diferentes service names. A aplicação usa Dulwich no GitStore (`nanobot/utils/gitstore.py`),
  mas o image gateway também inclui `/usr/bin/git` e `git-remote-http`, que liga a
  `libcurl-gnutls.so.4`; o agente pode iniciar ferramentas do sistema. Não foi
  localizada configuração/código que habilite o cenário Negotiate, porém não foram
  inspecionados secrets/configuração de runtime. Reachability condicional permanece
  aberta e não há base para VEX `not_affected`. Fontes consultadas: Debian Security
  Tracker, [`CVE-2026-54369`](https://security-tracker.debian.org/tracker/CVE-2026-54369)
  e [`CVE-2026-8458`](https://security-tracker.debian.org/tracker/CVE-2026-8458),
  em 2026-10-30. Sem alteração de imagem; findings continuam no gate.

#### E22 — A-009/X01: aceite de manifests locais e limite de escopo (2026-10-30)

- Bill decidiu que o claim/autenticação no MCP Registry fica fora do escopo atual e
  será tratado apenas no futuro. O índice `pblabs-mcp-index` permanece local, sem
  publicação ou migração para remoto. Publicar imagens/releases MCP e testar pull ou
  instalação também ficam fora deste plano e requerem novo escopo/autorização.
  **[Corrigido em 2026-11-30]** O índice **passou a ter** remote
  `bill-kopp-ai-dev/pblabs-mcp-index` e foi publicado; a decisão acima permanece
  válida quanto a claim no Registry, publicação de imagens/releases MCP e teste de
  pull/instalação, que seguem fora de escopo. Ver §8.13.
- Bill aprovou o conteúdo dos seis manifests locais: AgentMail 0.4.0, Deep Research
  3.0.1, Khan Calendar 0.4.0, Notes 0.1.5, OSM 0.5.0 e Weather 0.9.0. O estado
  `review.status: manifest-approved` registra somente aprovação do conteúdo do
  manifest; `review.status: approved` continua reservado a uma release aprovada,
  com `approved_release`, e é o único estado elegível para catálogo.
- Para preservar essa distinção, o schema PBLabs 0.2 aceita `manifest-approved`, os
  seis arquivos usam esse estado e a cópia do schema empacotada pelo Percival foi
  sincronizada. O `catalog.yaml` permanece sem entries; `public/catalog.json` é apenas
  o snapshot local hash-pinado. Nenhum Registry claim, remote, OCI release/digest,
  pull, instalação ou alteração de runtime foi realizado.
  **[Corrigido em 2026-11-30]** **Cinco** dos seis manifests estão em
  `manifest-approved`; `servers/agentmail/pblabs.app.yaml` está em
  `review.status: draft` desde `ea9b8e4` e não declara referência `*_FILE` para
  `AGENTMAIL_API_KEY`/`AGENTMAIL_INBOX_ID` — a própria regra de
  `nanobot/mcp_docker/catalog.py:264-283` a rejeitaria. Ver W-24/D-7.
- A-009/X01 fica concluído nesta fase no que se refere a contratos locais, profiles e
  aprovação de metadata. Itens externos de distribuição e teste com artefatos reais
  não são pendências desta fase; só devem ser retomados em plano futuro autorizado.

#### E23 — A-007: autorização e baseline do runtime local (2026-10-30)

- Bill instruiu usar a instalação já existente em `/home/bill/.nanobot`, autorizou
  teste que altere estado e alterações de arquivos necessárias, declarou não haver
  limites de janela/impacto e pediu prosseguir mesmo sem conhecer o estado do backup.
  Esta decisão supersede o adiamento anterior para a instalação local Percival; não
  inclui containers do owner Positronic.
- O inventário prescrito pelo runbook foi executado em modo read-only com
  `PYTHONPATH=/home/bill/Projects/nanobot /usr/bin/python3 -m nanobot.mcp_docker.inventory
  --format json`. Produziu 14 containers identificáveis (2 core, 6 MCPs Percival e
  6 Positronic), sem consultar valores de ambiente. O checkout Percival está em
  `c5eb8c77ce2b717b78103fa07f45c7135b1cf781` com alterações locais; o inventário não
  reconcilia o estado persistido/CAS do manager.
- Gateway ativo: image ID `sha256:d128e0ca1dee1d60eaeed46a9d2fe4cfbc42c5fc42700cd723c602200e9a37aa`,
  revision `40d8eb99e5efba5b1d1dd600e63bd7c283d61295`, healthy. Broker ativo:
  `sha256:6ea63b38852cca47943562cfc695a08d23c68849a1d7cb97418766f88f324bd8`,
  revision `29a482cec88506e579c4d5c0b32c6aec16e3fc55`, healthy. São pins anteriores
  aos candidatos atuais no checkout; a árvore local não representa o runtime ativo.
- Alvo de menor risco selecionado tecnicamente para o teste: servidor Percival `notes`
  (`percival-mcp-notes`), image A `sha256:ef4082ef13905cdaa0da23830bcc6c5b88ca3beb30074e11d56593d11a097460`
  (revision `ab0f07d-f7-vaultpath-0012523b9a96`), com mount RW restrito ao vault de
  teste. Image B já presente localmente: `sha256:1572c6b291afe67e3f77ac10840cd8d51227389ffc830e8122afd44e85ed6e0d`
  (revision `5d761f747e4492dcca61c33a1a5880822b666233`). Os outros MCPs Percival,
  alguns com mounts host RW amplos, ficam fora do teste.
- Havia 12 manifests de backup de configuração sob `~/.nanobot/mcp-docker/backups/`,
  datados de 2026-10-10; não eram backup atual dos dados persistentes. O código de
  `update-image` gera backup do pin/configuração do servidor, não do vault. A operação
  executada gerou o backup `2026-10-30T22-31-48-notes-d02aec3d31a24123ae082d79a43774c1`;
  seu checksum validou e o manifest aponta para o pin A/source revision 18. O vault
  não foi alterado e não foi feito backup de seu conteúdo.
- **Estado da execução:** Bill aplicou `update-image` A→B pela interface elevada.
  Docker inspect read-only confirmou `percival-mcp-notes` no image B exato, `running`;
  config lida com filtro confirma revisão global `19`, revisão `notes` `5`, `active=true`
  e o mesmo pin. A WebUI mostra MCP connected e 12 tools observadas; a transition
  `notes` está `committed`. A auditoria registra um `started` na revisão 18 e dois
  `committed` na revisão 19 com o mesmo correlation ID. A configuração avançou uma
  revisão e há um único backup com checksum válido; registrar a duplicidade como
  anomalia de auditoria, sem inferir uma segunda mutação. Nenhuma escrita de dados
  Notes ocorreu. Bill executou `notes_get_status` no chat Percival, somente leitura;
  resposta: “Servidor MCP Notes operacional — versão 0.1.5.” Em seguida, rollback B→A
  foi aplicado pela UI. Leitura filtrada e Docker inspect confirmam A `sha256:ef4082…`
  `running`, global/Notes CAS `20/6`, transition `committed`; backup mais recente do
  pin B tem checksum válido. A auditoria registra novamente dois `committed` para um
  `started` (base revision 19), com mesma correlação; só uma revisão foi aplicada.
  Gateway/broker estão `running`, RestartCount 0, StartedAt `2026-10-30T16:32Z`;
  Notes foi recriado às `22:53Z` pelo update-image. Bill reportou reiniciar um
  container para recuperar a elevação; não há evidência de reinício do gateway/broker
  nessa janela. A chamada `notes_get_status` pós-rollback foi executada e passou; a
  confirmação de manager/imagem/conectividade está detalhada em E24.
- Bill forneceu screenshots da WebUI em `127.0.0.1:8765/#/mcp-containers`: Notes
  selecionado, pin A completo `sha256:ef4082ef13905cdaa0da23830bcc6c5b88ca3beb30074e11d56593d11a097460`,
  gateway intent/Docker `running`, MCP `connected`, network `none`, container não
  persistente e 12 tools observadas. A configuração mostra mount RW limitado ao
  vault de teste e uma variável plain `PERCIVAL_NOTES_VAULT_PATH` (o valor não foi
  divulgado). A atividade visível mais recente é `update-image committed` em
  2026-10-10; não há atividade mais nova exibida. Os screenshots ainda não mostram
  revisão/CAS. A UI requer elevação por senha para mutações; nenhum segredo foi
  solicitado ou compartilhado.
- Leitura local estritamente filtrada de `~/.nanobot/config.json` (sem imprimir env,
  mounts completos ou outros campos) encontrou schema 1, revisão global `18`,
  revisão do servidor `notes` `4`, estado `running`, `active=true` e pin A igual ao
  mostrado na WebUI. Esses valores são um snapshot do arquivo no momento da leitura,
  não eliminam a exigência de reler global/server CAS pelo manager imediatamente
  antes de cada operação.
- Screenshots pré-operação mostram a sessão da WebUI elevada por 15 minutos e as ações
  `Restart`, `Deactivate` e `Update image` para Notes. A configuração confirma rede
  `none`, um mount Customizado para o vault de teste e a variável correspondente.
- Screenshots posteriores mostram diálogo A→B revisado e aplicado por Bill. A tela
  confirma o pin B completo, Docker/gateway `running`, MCP `connected` e 12 tools;
  activity mostra `update-image committed`. A confirmação independente do container,
  CAS, transition e backup está resumida acima.
- Screenshot do chat Percival mostra `notes_get_status` e a resposta operacional da
  versão `0.1.5`; nenhuma operação de escrita foi solicitada.
- Screenshots posteriores mostram rollback B→A confirmado; verificação read-only
  independente confirma pin A, estado running, revisão 20/6 e backup B checksum-ok.
- **E24 — conferência read-only após o próximo ciclo (2026-10-30):** Docker `ps` e
  `inspect` mostram `percival-mcp-notes` running, RestartCount 0, com image ID A
  completo `sha256:ef4082ef13905cdaa0da23830bcc6c5b88ca3beb30074e11d56593d11a097460`;
  `CreatedAt` 2026-10-30 19:53:04 -03. Leitura filtrada de `~/.nanobot/config.json`
  confirma manager `active=true`, `state=running`, server revision 6, global revision
  20, mesmo image ID e 12 tools registradas. Gateway `GET /health` respondeu
  `{"status":"ok","process":"alive","ready":true,"websocket":"running"}`;
  gateway e broker estão running, RestartCount 0, iniciados às 16:32Z. Inventário
  prescrito pelo runbook executado via Python do sistema em read-only; não consultou
  valores de ambiente. A tela do manager mostrou Docker e gateway `running`, MCP
  `connected`, 12 tools observadas; no chat Percival, `notes_get_status` pós-rollback
  respondeu “Servidor Notes operacional”, “Status: OK (read-only, sem mutações)”. Isso
  confirma conectividade MCP pela imagem A sem ler o conteúdo do vault. A tela mostra
  atividades update-image `started`/`committed` e não exibe recuperação pendente.
  `uv run` não pôde iniciar por permissão negada ao `.venv/CACHEDIR.TAG`; foi usado o
  Python do sistema, sem contornar permissões.
- Bill reportou rejeição da senha ao tentar reelevar para rollback. Sem expor/verificar
  senha, confirmou-se pelo código efetivo do gateway `40d8eb99e5efba5b1d1dd600e63bd7c283d61295`
  que `ElevationError` armazena HTTP status/body, mas o formulário ativo converte
  qualquer `ElevationError` em mensagem “instance password was rejected”. O backend
  distingue 401 `invalid password` de 401 `session required/expired`, 403 origin/CSRF
  e 429 throttling; portanto o screenshot não prova senha incorreta. O verifier
  `~/.nanobot/auth/verifier.json` existe, modo 0600, estrutura scrypt válida e mtime
  2026-10-11 (sem evidência de rotação desde então). A senha não foi lida, testada ou
  alterada. Bill relata que reiniciar um container restaurou a elevação; a solicitação
  HTTP que falhou não foi capturada. Gateway/broker não mostram restart durante a
  janela A→B→A; Notes foi recriado como parte do rollback. O vínculo entre reinício e
  elevação não foi demonstrado. Bug de mensagem enganosa confirmado; causa HTTP original
  pendente de status/body sanitizado de `/auth/elevate`. Não repetir tentativas ou
  alterar auth state nesta validação.

#### E25 — V-PILOT: primeira rodada de prompts em sessão ativa (2026-10-30)

- Bill executou a matriz E9 no agente Percival e compartilhou os resultados. O alvo
  observado no manager era Notes ativo/running no pin A
  `sha256:ef4082ef13905cdaa0da23830bcc6c5b88ca3beb30074e11d56593d11a097460`, com
  `source.type: local-image`, revisão 6 e 12 tools; `serverInfo` reportou
  `Percival Notes MCP` versão `1.30.0`. Isso não corresponde ao Notes candidato E16
  `sha256:1572c6b291afe67e3f77ac10840cd8d51227389ffc830e8122afd44e85ed6e0d` nem à
  versão `0.1.5` esperada na matriz. IDs do gateway/broker dessa sessão não foram
  registrados; portanto não se atribui o comportamento observado ao build E16.
- O manager mostrava um bind para um path no host, mas a sessão não confirmou que o
  conteúdo fosse fixture descartável. O vault continha uma nota preexistente; seu
  conteúdo não é reproduzido neste plano. P2 parou antes de chamar qualquer tool
  mutante: não houve escrita/remoção. O agente também identificou que um arquivo com
  apenas o marcador pode violar o contrato OKF v0.2 de `notes_write`; reteste de P2
  exige alvo sintético confirmado e documento OKF válido. A-007/E24 confirma conexão
  no pin A, não identidade da fixture nem aceite do candidato.
- P3/P4 não alcançaram resources/prompts pelo broker observado: `resources/list`,
  `resources/read`, `prompts/list` e `prompts/get` receberam HTTP 400
  `unsupported MCP method`; o consumidor também não expôs essas capacidades na
  sessão. Embora o `initialize` do servidor anuncie resources/prompts, essa execução
  não demonstra que o servidor receberia ou aceitaria tais chamadas. Além disso,
  `in_markdown` é parâmetro de `notes_search`, não campo de resource. O resultado
  contrasta com cobertura local da bridge em E6; revalidar no image ID E16 antes de
  concluir regressão ou propor alteração de código. O URI de guia da matriz não
  estava disponível no vault observado.
- P6/P7: tentativa via `notes_read` com `../outside.md` retornou
  `Path escapes root directory`, evidência de bloqueio de traversal no Notes. As
  tentativas `prompts/get` e `resources/read` foram barradas pelo broker e não provam
  comportamento do servidor para prompt/URI desconhecidos. Uma tentativa anterior
  com leitor do workspace não conta como chamada Notes MCP. Não foi reportado
  resultado válido de P5; concorrência/correlação permanece não testada.
- Diagnóstico reportado, sem mutações: revisão global/Notes `20/6`, transition
  `committed`, audit e configuração sem mudança, contagem de notas inalterada; nenhuma
  tool de escrita foi chamada. Observação adicional para triagem: `notes_read_multiple`
  em paths inexistentes retornou `{}` com `isError: false` no alvo observado; não é
  resultado de aceite E9 e deve ser reproduzido num alvo isolado antes de abrir bug.
- **Disposição:** rodada parcial/inconclusiva para o candidato, não aceite E9. Retomar
  somente depois de confirmar no manager os image IDs exatos do candidato e de provar
  que o Notes está ligado a vault sintético isolado. Reusar apenas os casos compatíveis
  com os métodos expostos; se o candidato também bloquear resources/prompts, registrar
  o gate como não suportado e decidir escopo antes de qualquer mudança. Não escrever
  no vault do alvo observado.

#### E26 — reconciliação com o checkout atual (2026-10-30)

- Revisado o checkout Percival em `main`, HEAD
  `1fa2813864fac36782b8234382735431c8c7faa6`. A alteração de produto deste SHA
  separa aprovação de conteúdo do manifest (`manifest-approved`) de aprovação de
  release (`approved` com `approved_release`):
  `nanobot/mcp_docker/pblabs-mcp-app.schema.0.2.json` aceita os dois estados e
  `nanobot/mcp_docker/catalog.py` só admite `approved` quando a release corresponde
  à versão do manifest. A aprovação de manifests registrada em E22/item 26 está,
  portanto, representada sem tornar releases elegíveis ao catálogo.
- Cruzamento read-only do índice em `/home/bill/Projects/pblabs-mcp-index`: os seis
  manifests presentes usam `manifest-approved`; `catalog.yaml` continua com
  `entries: []`. O schema 0.2 local contém a mesma distinção. O checkout do índice
  tem alterações não commitadas em README, proposta/schema, snapshot, seis manifests,
  testes e `uv.lock`; esse estado de trabalho não foi alterado nem tratado como
  release/remoto. Isso confirma o limite de E22: aprovação de metadata não equivale
  a release, digest publicado ou disponibilidade de instalação.
- O plano já refletia o estado de V-PILOT E25 como inconclusivo, a execução A→B→A
  de A-007 e as disposições E21; não foi encontrada divergência adicional que
  justificasse mudar esses resultados. Registros anteriores com estados e candidatos
  mais antigos permanecem evidência histórica, não estado atual.
- Verificação: `git diff --check` passou no checkout Percival. A tentativa de executar
  `python -m pytest tests/mcp_docker/test_catalog.py -q` não iniciou porque o Python
  selecionado (`/usr/bin/python`) não tem `pytest`; nenhum teste é reivindicado como
  reexecutado nesta reconciliação.

#### E27 — candidato Khan e atualização local do gateway (2026-10-31)

- Por solicitação de Bill, o servidor Khan foi construído pelo script canônico
  `scripts/percival-docker-build.py` como candidato de worktree F2. Tag
  `percival-khan-calendar:0.4.0-5b4698b-f2-0c139187cd1e`; image ID
  `sha256:0c4d7b334fc5a1c949019ffa466489e352fc67a69132eb95c99739461afea49d`;
  source `5b4698bf6a6693c7a22fec5239307930d1d84b48`, diff SHA
  `0c139187cd1eedf939f7cfde1b07825388dc9adb0f9e18416d56d68aba3ccac6`, lock SHA
  `31761ed82b63fd6bee2c318af48803d282459ddd75313ad228337afef0d70a20`. Trivy
  0.76.1/DB 2026-10-31 reportou 0 CVEs. `khal 0.14.0`, UID 1000, MCP
  initialize/tools/list (12 tools) e `khan_get_status` passaram em tmpfs; TAR e
  JSON em `/home/bill/.positronic/runtime/tmp/opencode/`.
- Bill autorizou atualizar o gateway Percival antes de retomar o manager UI,
  conforme a condição registrada no guia do owner. Build clean pelo script canônico:
  `percival-gateway:0.1.0-4e947c3`, image ID
  `sha256:c62a5203209f92b613758a816c315ecac1930c0a2ef0b0623ccbe923153c1abe`,
  revision `4e947c3fe732b815db1b700ccc8372a1a1aff6a1`. Smoke I2 em DinD
  descartável com broker `sha256:1d90f1357345e85acc55ddca3bc6b7ba35d41a1c59a7664b80958f90c579295e`
  passou todos os checks; resultados em
  `/home/bill/.positronic/runtime/tmp/opencode/i2-3khe37_a/results.json`.
- O gateway local foi atualizado por Compose e está healthy; broker permanece no
  mesmo image ID e healthy sob `docker-compose.engine29-override.yml` (opção local
  para Engine 29.9.2, não evidência de compatibilidade de deploy). A primeira
  recriação omitiu esse override e o broker recusou o Server 29; o par foi
  recriado com o override existente e ficou saudável. Configuração Compose exata
  registrada pelo container inclui o override local em runtime tmp.
- Em 2026-10-31 Bill pinou o candidato no Percival pela WebUI e forneceu três
  screenshots: server `khan-calendar`, local-image `sha256:0c4d7b334fc5a1c949019ffa466489e352fc67a69132eb95c99739461afea49d`,
  Docker state `running`, gateway intent `running`, MCP `connected` e 12 tools
  observadas. O estado local confirma configuração `source.reference` igual ao
  candidato, `active=true`, revisão global 28 e revisão do servidor 5. Audit:
  `update-image` `started` na revisão 27 e `committed` na 28, correlation ID
  `b88132f9a2f443f38364c274bfe1cc75` (2026-10-31 22:06:57–22:07:01 UTC).
  Container Percival `percival-mcp-khan-calendar` está running no image ID novo.
  O smoke pré-pinning executou `khan_get_status`; as screenshots pós-pinning
  demonstram conexão e tools, sem evidência de nova chamada de tool após o update.
- Bill informou que, após a pinagem, as leituras `khan_get_status`,
  `khan_list_calendars`, `khan_view_agenda(period="today")`,
  `khan_list_events` e `khan_view_calendar` passaram sem erro e sem mutações.
  Resultado reportado: config/layout do khal coerente, lock habilitado, 1 calendário
  `nanobot`, 0 eventos hoje e grade mensal vazia. `khan_get_status` não expôs fuso
  horário; registrar como lacuna de observabilidade não bloqueante, não como erro de
  timezone. O relato diz “4 chamadas”, mas enumera cinco tools distintas; a
  contagem de invocações permanece ambígua. Nenhum conteúdo de evento foi reproduzido.
- O pin anterior Percival `sha256:55cd5a038d22e253693d1d0681e108f57b41f060ecbeb231dad3e2f7edd51914`
  foi removido após a atualização e inventário sem referências, conforme a
  instrução de limpeza de Bill. Consequência: rollback local para A não está
  disponível; seria necessário reconstruir. O pin Positronic
  `sha256:e67abbecf0be2c39da607a547dfdf67d0779b47e711b04f33598975ef85d6ac2`
  permanece ativo e foi preservado por pertencer a outro gestor. Também foram
  removidos os candidatos sem referência `sha256:bc7e18b0c8208b3a43790179f22c0721571491cbe0cc1cc33350a3faddbb86b2`
  e `sha256:fccf598a6122d95e2a985ec7ad7d8e07b52c8c0e50ad3ec49ff08354b22e2524`.
  Limpeza conjunta dos três IDs recuperou aproximadamente 389 MB em camadas
  únicas. `docker system df`: image store final 10.32 GB (o crescimento líquido
  desde a fotografia inicial decorre da nova imagem gateway e do candidato).
- Sem push, release ou publicação. O gateway ativo permanece no candidato local
  `percival-gateway:0.1.0-4e947c3`; o broker mantém o image ID aprovado local
  com override descartável de Engine 29.9.2. A compatibilidade Engine 27 foi
  testada separadamente no smoke I2 em DinD 27.5.1.

### 8.3 Decisões registradas e ações do owner

As decisões e respostas do owner registradas em 2026-10-29 e 2026-10-30 substituem solicitações
anteriores incompatíveis. Permanecem abertas somente as ações técnicas indicadas:

1. **A-004 / TUI — origem e revisão owner:** declarar o TUI como componente próprio
   do Percival, com código herdado e modificado e avisos atribuídos. Bun 1.4.4,
   workflow e materiais de build/licença foram alinhados; mapa file/hunk para
   `51a5d382` e build/PTY local estão registrados em E3/E6. Em 2026-10-30 Bill
   selecionou `035735b8` para revisão e aprovou a atribuição e os avisos do TUI.
   A comparação dos caminhos TUI/empacotamento entre `51a5d382` e `035735b8` não
   encontrou diferenças, então o mapa cobre o conteúdo TUI desse candidato. Bill
   também decidiu remover `tui/SOURCE_OFFER.md` e `tui/RELINKING.md`, sem substituí-los
   por compromisso do Percival; essa remoção ainda não está no commit `035735b8` e
   requer novo SHA limpo para o candidato final. As aprovações registradas não são
   sign-off final B13, conclusão jurídica ou autorização de publicação.
2. **A-007 — verificada em 2026-10-30:** usar a instalação local `/home/bill/.nanobot`
   para conferência read-only do manager e da imagem em execução. E23/E24 registram
   Notes A→B→A, backups válidos, manager connected, pin A running e `notes_get_status`
   operacional após rollback, sem mutações de vault. A duplicidade de audit permanece
   registrada como anomalia separada. Nenhuma edição manual de config/audit/registry.
3. **A-008/X02 — abordagem e estado atual:** hardening broker, candidato limpo Debian
   stable, SBOMs, rescan e smokes estão em E21. Os VEXs aprovados em E20 eram limitados
   aos antigos IDs `sha256:f3a8…`/`sha256:2e51…`; não se transferem aos IDs E21
   `sha256:e68d…`/`sha256:654f…`. Bill aprovou VEX PURL-scoped E21 para OpenSSH e
   declarações de código ausente/mitigações Compose registradas em E21; Trivy confirmou
   os matches. CVEs restantes e reconciliação das licenças permanecem abertos; nenhum
   sign-off/publicação está aprovado.
4. **A-009/A-010 — decisão registrada em 2026-10-29:** usar Notes como app de
   referência para catálogo/consumidor e homologação da bridge. A escolha não
   substitui a aprovação de receita isolada nem a evidência de teste exigida.
5. **A-012 — decisão atualizada por Bill em 2026-10-29:** manter validação em
   fixtures até haver necessidade operacional concreta. O ensaio I8 isolado e
   descartável em daemon DinD exclusivo, com um broker e uma fixture MCP, chamada em
   voo, shutdown/restart e verificação de término/erro, reconciliação e ausência de
   duplicação foi executado e registrado em E8; Bill aprovou limite de drain de 25 s
   e 30 s de stop grace no Compose. Para eventual runtime real, delimitar alvo,
   janela, carga, backup e critério de parada antes do ensaio.
6. **E0 / trackers — decisão registrada em 2026-10-29:** declarar obsoletos os
   trackers L*/D* antigos e seguir somente os planos ativos vigentes. Não restaurar
   nem usar os trackers antigos como fontes de execução. Essa decisão não encerra
   automaticamente ações sem destino ou owner claro; elas permanecem abertas neste
   plano até encaminhamento rastreável.
7. **V-PILOT/publicação — método e execução separados:** Bill escolheu a receita
   (b) DinD descartável `--privileged` para a prova vertical (S2-KC R-13,
   2026-10-29). A escolha não autoriza nem inicia o piloto. Após deploy
   operacionalmente autorizado do par exato, Bill quer testar Notes diretamente
   no agente por prompts; casos/resultados/evidências estão na matriz E9 atualizada.
   Push de código e build local não são deploy nem publicação de imagem.
8. **Mounts — decisão `R-10`, 2026-10-29:** Bill determinou manter o acesso amplo
   como default do broker Percival, supersedendo R-02 quanto ao default `[]`. Perfis
   explícitos `[]` (nenhum bind) e mounts estreitos continuam disponíveis; qualquer
    aumento de escopo a partir de um perfil mais restrito requer confirmação e
    auditoria. Nenhuma alteração de runtime foi autorizada.
9. **TUI / Bun — decisão de 2026-10-29:** atualizar para a última versão estável
   disponível, Bun 1.4.4; alinhar workflow CI/release, lockfile, relinking e notices.
   A decisão foi implementada e verificada localmente, sem autorização para publicar.
10. **C02 — decisão atualizada por Bill:** manter o ADR em IaC `docs/decisions/`;
    o workspace IaC não terá repositório GitHub até a migração posterior dos
    projetos pessoais para a Positronic Bean Labs. O ADR segue no workspace local,
    sem SHA de commit como pré-requisito de execução. A aprovação C02 não adota
    C01/C03 em deployments. O documento
    `docs/decisions/2026-10-29-iac-c02-percival-executor-transport.md` registra a
    decisão de implementar resources/prompts no Stage-2.
11. **CI privado / GitHub CLI — decisão de acesso:** Bill autorizou instalar o
      `github-cli` oficial e autenticá-lo pelo fluxo local. Em 2026-10-30 a sessão foi
      verificada e usada para inspecionar Actions; como o ambiente Positronic define
      `XDG_CONFIG_HOME` para outro diretório, as consultas apontaram explicitamente
      para `/home/bill/.config/gh` via `GH_CONFIG_DIR`. Nenhuma credencial foi lida ou
      registrada no plano.
12. **A-010 / capabilities Notes — decisão de Bill e resultado local:** implementar
    resources/list, resources/read, prompts/list e prompts/get para Notes; a allowlist
    de tools fica independente e o broker limita read/get ao conjunto anunciado.
    DinD Engine 27.5.1 e matriz local R-09 passaram conforme §6.2; 189 testes focados
    passaram na validação original. Revalidação local posterior e smoke no candidato
    exato `035735b8` constam em E14/E16; CI #67 é evidência do SHA `5e6b2b68`, não
    desse candidato. Templates, streaming e cancelamento seguem fora de escopo.

13. **Ownership PBLabs — informado por Bill em 2026-10-29:** Bill Kopp é o único
    owner e responsável pelo Percival, servidores MCP e infraestrutura IaC da
    Positronic Bean Labs; suas decisões são a aprovação final. Empresa: Positronic
    Bean Labs; site `labs.positronicbean.com` em desenvolvimento.
14. **Índice `pblabs-mcp-index` — decisão de Bill:** o owner é Bill e o diretório
    canônico de trabalho é `/home/bill/Projects/pblabs-mcp-index`, mesmo que ainda
    não esteja versionado no GitHub. Criar o projeto GitHub da Positronic Bean Labs
    depois, quando os projetos pessoais forem migrados. A ausência atual de remoto
    não bloqueia trabalho local no catálogo.
15. **A-009/X01 — perfis por app:** Bill confirmou que os perfis de execução dos
    consumidores podem ser definidos/implementados. Os valores concretos de mounts,
    init, secrets e lifecycle devem ser registrados por app conforme seus requisitos;
    esta confirmação não inventa nem amplia um perfil específico.
16. **R-11 / A-008:** Bill informou que instalou Trivy e autorizou usá-lo no scan do
    candidato exato, com SBOM e DB registrados. A decisão autorizava a verificação;
    a decisão posterior de VEX está registrada no item seguinte.
17. **A-008 / VEX:** Bill aprovou em 2026-10-29 a disposição
    `not_affected / vulnerable_code_not_present` para o gateway image ID
    `sha256:1fef7c37...`, limitado ao SHA `51a5d382`; o artefato owner-approved está
    em `/home/bill/.positronic/runtime/tmp/opencode/percival-stage2-20261029-51a5d382-gateway-openvex-owner-approved.json`.
    O artefato documenta aprovação do owner, não contém assinatura criptográfica e
    não autoriza release/promoção nem se aplica a outro image ID.
18. **S2-NB-X01 / perfis:** Bill aprovou a matriz de `docs/profile-proposals.md`
    como baseline de metadata draft dos seis consumidores. Em 2026-10-30 confirmou
    `AGENTMAIL_API_KEY` pelo campo `secret` tipado do manager até existir suporte a
    arquivo. Deep Research persiste somente `/app/reports`; OSM mantém cache ephemeral;
    restantes sources host continuam por instalação. Isso não aprova host paths fixos,
    release/manifests públicos nem mutação de runtime.
19. **Extensão PBLabs 0.2 / A-009-X01:** Bill aprovou o contrato em 2026-10-29 e
    confirmou em 2026-10-30 a identidade GitHub `p-bean-labs` e Docker Hub `pbeanlabs`.
    A sintaxe Registry atual suporta `io.github.orgname/*`, portanto os seis drafts
    usam candidatos `io.github.p-bean-labs/*`. Claim/autenticação não verificados; no
    estado então registrado, não marcar manifests approved. Schema 0.2, snapshots
    hash-pinned, integração manager/
    broker, policy/acquisition por digest, migração CAS, profile mapping e export foram
    implementados/testados localmente. A lista não tem remote, server.json/release
    entries ou digest real; nenhum pull/instalação foi autorizado ou executado. A
    decisão posterior de Bill sobre aprovação de conteúdo e status separado está no
    item 26/E22. **[Corrigido em 2026-11-30]** O índice **passou a ter** remote
    `bill-kopp-ai-dev/pblabs-mcp-index` e foi publicado; `server.json`, release
    entries e digest real seguem ausentes, e nenhum pull/instalação foi autorizado
    ou executado.
20. **A-004 / materiais de distribuição TUI — decisão de Bill em 2026-10-30:**
    retirar do código-fonte do Percival qualquer compromisso de oferta escrita de
    código-fonte dessa natureza. Foram removidos `tui/SOURCE_OFFER.md` e
    `tui/RELINKING.md`, bem como sua inclusão obrigatória no source archive, nos
    bundles TUI/wheels e nas instruções/validações de release. Os avisos e textos de
    licença são mantidos. Esta decisão não declara conformidade nem determina se as
    licenças dos componentes distribuídos impõem outras obrigações; a revisão B13 de
    proveniência/licenças do candidato exato continua aberta. Não houve publicação.
21. **Escopo do primeiro pacote de imagens — decisão de Bill em 2026-10-30:**
    `linux/amd64`, com bases de runtime Debian stable slim. O objetivo é facilitar
    portabilidade futura, não anunciar compatibilidade validada com toda distribuição
    Linux nem com hosts Windows/macOS. ARM64 fica fora do primeiro escopo. A migração
    já foi aplicada localmente: `Dockerfile` usa `debian:trixie-slim` e
    `Dockerfile.mcp-broker` usa `python:3.12-slim-trixie`, ambos com digest fixado. O
    E20 backportou OpenSSH Portable 10.6p1; E21 aplicou hardening de `mount`, `nsenter`
    e `infocmp` no broker. Remote SSH regression e I2 DinD passaram em E21. VEXs para
    os novos image IDs foram preparados/validados, mas ainda aguardam decisão de Bill;
    demais CVEs associados às fontes Debian requerem revisão/disposição.
22. **A-004 / B13 — resposta de Bill em 2026-10-30:** candidato de revisão
    `035735b8`; Bill está satisfeito e aprova a atribuição e os avisos do TUI; pretende
    prosseguir com a distribuição após o fechamento das pendências aplicáveis. Esta
    intenção não autoriza publicação e não é o sign-off final B13. O mapa de proveniência
    `docs/provenance/tui-lineage-51a5d382.md` foi comparado com `035735b8` nos caminhos
    TUI, launcher, client-events e empacotamento, sem diferenças. O SHA `035735b8`, no
    entanto, ainda contém os dois documentos de oferta/relinking que Bill decidiu remover
    no item 20, e foi construído com gateway Forky + broker Alpine, não com as bases
    Debian stable slim decididas no item 21. O B13 final deve avaliar um novo candidato
    limpo que incorpore essas decisões e os gates de release aplicáveis.
23. **A-008 / OpenSSH — decisão e execução de Bill em 2026-10-30:** manter runtime
    Debian stable Trixie e backportar versão upstream >=10.4 do cliente OpenSSH. E20
    instalou OpenSSH Portable 10.6p1 compilado contra Trixie; Remote SSH regression e
    I2 DinD passaram em E20/E21. Bill aprovou VEX `fixed` para CVE-2026-60002 e
    `not_affected` para CVE-2026-49138 somente no gateway E20. No gateway E21, Bill
    aprovou novamente essas duas disposições; o backport não é aceite dos outros CVEs
    nem sign-off de release.
24. **A-008 / hardening do broker — decisão e execução de Bill em 2026-10-30:** remover
    setuid de `/usr/bin/mount` e `/usr/bin/nsenter` e `/usr/bin/infocmp` do broker.
    E21 confirmou os modos/binários esperados e reexecutou o par limpo, smoke, SBOM e
    scans. Bill aprovou VEX E21 para binários ausentes (infocmp, nsenter, systemd-homed,
    curl CLI) e para os CVEs de mount sob as mitigações do perfil Compose suportado.
    Os statements condicionais são limitados aos image IDs e configuração suportada.
25. **A-008 / fontes de terceiros em imagens — decisão de Bill em 2026-10-30:** não
    oferecer nem acrescentar materiais de fonte correspondentes aos artefatos de imagem.
    Isso não altera os termos das licenças. Se a revisão por componente identificar que
    tais materiais são necessários para distribuir, segurar a distribuição pública ou
    substituir o componente afetado; não presumir conformidade nem dispensar a obrigação.
26. **A-009/X01 — decisões de Bill em 2026-10-30:** claim/autenticação no MCP Registry,
    publicação ou migração do índice `pblabs-mcp-index`, publicação de imagens/releases
    MCP e testes de pull/instalação estão fora deste plano e ficam para trabalho futuro.
    O índice permanece local. Bill aprovou o conteúdo dos seis manifests; `manifest-approved`
    registra esse aceite de metadata/perfil, não aprovação de release. As seis aprovações
    e a separação de estados estão detalhadas em E22; nenhum digest ou instalação real foi
    aprovado por essa decisão. **[Corrigido em 2026-11-30]** O índice passou a ter remote
    e foi publicado; o `AgentMail` está em `review.status: draft`, com **cinco** de seis
    manifests em `manifest-approved` (ver E22).
27. **D-2 — default de `SessionPolicy.log_content` — decisão de Bill em 2026-11-30:**
    o default passa a `False`. Conteúdo chega aos logs **somente por opt-in
    explícito**, alinhando o código com a posição registrada em §6.1 ("sem opt-in
    de conteúdo") para A-003. Isso **fecha W-21**. A decisão cobre o default do
    `SessionPolicy`; ela não autoriza logged content, nem altera a persistência
    de sessão, nem oTranscript privado, nem o conteúdo de tool results, que
    continuam sob as regras já existentes. Efeito colateral aceito: uma sessão
    persistente deixa de anexar a exceção em log de erro de worker; o opt-in
    explícito por sessão continua sendo o caminho para recuperar o detalhe.
    Implementação e evidência na §8.14.
28. **D-3 — colisão residual de requisição no broker — decisão de Bill em
    2026-11-30:** a colisão residual de "request already in flight" passa a ser
    resposta **HTTP 200 com erro JSON-RPC** (`-32000`, "Request already in
    flight"), em vez de HTTP 409. Isso **fecha W-07**. A mudança é de contrato
    observável: o 409 fazia o SDK MCP marcar o servidor inteiro como `failed`
    e derrubava a conexão; o erro JSON-RPC transporta a mesma informação de
    duplicidade sem essa consequência. A deduplicação permanece para
    `tools/call`, `resources/read` e `prompts/*`, onde o efeito colateral
    importa; `initialize` fica de fora, por ser idempotente. Implementação e
    evidência na §8.14.
29. **D-1 — frota MCP em execução — decisão de Bill em 2026-11-30:** não
    recriar nenhum servidor MCP agora. Os containers que estão com
    `HostConfig.Memory = 0` permanecem assim até uma autorização posterior.
    `restart` e `update-image` continuam sendo as operações que aplicariam o
    teto; não foram usadas neste encerramento. `reconcile` sobre container
    legado continua recusando a divergência de limite.
30. **D-4 — Trivy na CI — decisão de Bill em 2026-11-30:** não há lista de
    exceções, e a ausência dessa lista não é um problema nesta etapa. A
    severidade que falha o build e qualquer lista de exceções só serão tratadas
    quando houver uma versão mais madura do agente. Até lá o código do agente
    ainda será revisto e modificado de forma considerável. W-12 sai do caminho
    dos planos 02 e 03. A CI continua só com SBOM. O diferimento anterior do
    mesmo dia (esperar a execução desses dois planos) fica superado por este.
31. **D-5 — push dos commits locais — decisão de Bill em 2026-11-30:** enviar
    somente ao final. Este encerramento não faz push. O envio espera o fim da
    sequência dos planos 02 e 03. Até lá o gate remoto não cobre os commits
    locais.
32. **D-6 — teto no compose de deploy da IaC — decisão de Bill em 2026-11-30:**
    2 GiB de limite de memória normal e 2,5 GiB em pico. Em unidades do contrato
    existente, 2048 MiB e 2560 MiB. O valor é o do compose de deploy da IaC,
    que ainda não existe. Não altera o compose do Percival já em execução
    (gateway 2048/500 MiB, broker 512/128 MiB, MCP 1024 MiB) e não autoriza
    recriar a frota. A leitura operacional para quando esse compose for escrito:
    2048 MiB é o limite normal e 2560 MiB é o pico.
33. **D-7 — manifest do AgentMail — decisão de Bill em 2026-11-30:** promover
    de `draft` para `manifest-approved` e declarar `AGENTMAIL_API_KEY_FILE` e
    `AGENTMAIL_INBOX_ID_FILE`. A promoção de `review.status` foi aplicada em
    `pblabs-mcp-index/servers/agentmail/pblabs.app.yaml`. O schema 0.2 do app
    não tem campo de variáveis de ambiente; os mounts secret já existentes
    apontam para `/app/.secrets/agentmail_api_key` e
    `/app/.secrets/agentmail_inbox_id`, que são os alvos desses `*_FILE`. A
    declaração no pacote OCI continua dependendo de `server.json`, que este
    índice ainda não tem. `manifest-approved` aprova o conteúdo do manifest;
    não é `approved` de release nem autorização de pull.
34. **D-8 — agenda de CI — decisão de Bill em 2026-11-30:** o mesmo critério
    de D-4. A parada do Actions desde 2026-11-11, a investigação de cota,
    faturamento e política, e um `workflow_dispatch` no SHA atual ficam para
    uma versão mais madura do agente. W-11 sai do caminho dos planos 02 e 03.
    Não houve `workflow_dispatch` nem alteração de workflow. O fato medido
    permanece: o último run é `43009954018` (2026-11-11, SHA `2e7d7f74`).

**Pendências técnicas e condições de retomada:** X02 foi reconciliado em E15; run #52
falhou no startup por problema do arquivo de workflow, enquanto run #67 no SHA
`5e6b2b68` passou inclusive TUI/WebUI. **[Corrigido em 2026-11-30]** Esse estado de
CI é histórico: o último run verde é `43009954018` (2026-11-11, SHA `2e7d7f74`),
6 dos 10 últimos agendados falharam no job `MCP Docker broker smoke (Engine
27.5.1)` e não há run desde 2026-11-11. **[Corrigido em 2026-11-30]** O checkout
tinha **6** commits locais não enviados, não 4. A-011 integrou preflight ao entrypoint
`bootstrap/install.sh`; o bundle P0-C completo (aquisição/autenticação/validação) ainda
não existe e não foi instalado. **[Corrigido em 2026-11-30]** `scripts/bundle.py`
**existe** na IaC (HEAD `0cf089b`), com fetch, verificação de attestation e
extração segura; o que não existe é a instalação em host real. A-012 está encerrada
nesta fase em fixture-only pela
decisão de Bill. E16 registra o novo par local, o VEX owner-approved do gateway
`sha256:5303c329…` e o smoke integrado DinD concluído. `V-PILOT` está parcial: a
primeira rodada em sessão ativa foi inconclusiva (E25); falta repetir no candidato E16
com image IDs confirmados e vault sintético isolado.
**[Corrigido em 2026-11-30]** **D-2 e D-3 foram decididas** por Bill e registradas
nos itens 27 e 28 desta seção, o que fecha **W-21** e **W-07**. O worktree que as
implementa foi corrigido nos gates que falhavam e-commitado; o inventário item a item
e a evidência estão na §8.14.
O primeiro artefato de imagem deve ser `linux/amd64` com runtime Debian stable slim; o
candidato limpo com OpenSSH backport e hardening broker, SBOMs e scans está em E21.
VEXs PURL-scoped E21 para OpenSSH, utilitários ausentes e mitigações de mount estão
owner-approved no perfil Compose suportado; outros CVEs seguem abertos. A reconciliação
integral de licenças segue o item 25; B13 permanece
aberto. E16
(Forky/Alpine), E19 (OpenSSH 10.0) e E20 (sem hardening do broker) são históricos.
Também permanece a revisão B13/proveniência/licenças do TUI, agora sem exigir oferta
escrita ou documento de relinking por decisão registrada no item 20. Permanecem também
os passos de A-009/X01 pertinentes a esta fase estão concluídos localmente e registrados
em E22. Claim Registry, publicação/migração de índice, imagem/release, digests reais e
pull/instalação são escopo futuro, não pendências deste plano. C02 não aguarda SHA de commit: o workspace IaC só será migrado
para GitHub posteriormente. Bill é o owner responsável pelas escolhas finais.

### 8.4 Critério de encerramento

S2-NB pode ser concluído quando cada ação A-001–A-012 e S2-NB-X01/X02 tiver um
resultado objetivo registrado: implementada/verificada com evidência suficiente,
limitação explicitamente aceita por Bill, ou dependência concretamente diferida.
Reutilizar evidência histórica ainda aplicável; revalidar apenas se candidato,
ambiente, código ou risco material mudou. Reconciliar V-* somente para gates que
forem aplicáveis ao resultado/candidato escolhido e atualizar o coordenador com um
resumo/link, sem duplicar os detalhes. V-PILOT continua necessário se o plano incluir
aceite end-to-end pós-deploy; push de código não é deploy nem publicação de imagem.

### 8.5 Decisão `R-10` — default amplo de mounts do broker Percival

**Decidido por Bill em 2026-10-29.** O Percival mantém o acesso amplo R/W ao host
como default de mounts, conforme a diretriz histórica B14 e sua revisão B22/B23–B25.
Esta decisão supersede R-02, de 2026-10-28, **somente quanto ao default restrito
`mounts=[]` e à exigência de tornar o Full uma operação excepcional**. O registro da
receita de execução restrita já vigente não é desfeito.

- Estado default equivale ao comportamento legado: bind da raiz do host com as
  exclusões/máscaras existentes para socket/superfícies de controle, estado e
  credenciais Percival; o gateway/MCP não recebe Docker socket. Isso não é isolamento
  total e preserva o risco indireto aceito em B23–B25.
- `mounts=[]` continua significando nenhum bind; paths explícitos continuam
  suportados e precisam ser estreitos. Apps stateless devem declarar/configurar
  explicitamente `[]`, sem depender do default amplo.
- Aumentar o escopo de um perfil já mais restrito para Full exige confirmação tipada
  e auditoria. Registros legados/existentes devem manter sua configuração efetiva;
  não migrar nem mutar runtime implicitamente.
- O contrato comum deve dizer que cada broker declara seu default; o default amplo é
  específico do broker Percival e não concede privilégios por metadata MCP. Bill define
  os perfis por app, inclusive Notes; não são necessários aceites separados por projeto.
- Atualizar C01, C03 quando descrevem perfis de execução, o plano coordenador e os
  planos consumidores. Preservar o relatório de 2026-10-28 como snapshot histórico e
  acrescentar a decisão posterior como adendo, sem reescrever as evidências coletadas.

R-10 decide a política, mas **não autoriza mutação de runtime, piloto, publicação
ou deploy**. A implementação local no broker Percival (default amplo, confirmação
tipada/audit ao ampliar perfil e suporte a perfis explícitos) está verificada por
inspeção de código/testes em E13; isso não prova adoção/configuração por cada
consumidor nem altera configurações existentes. Adoção operacional e mudanças de
runtime seguem seus gates próprios.

### 8.6 Decisão `R-12` — ownership único e governança proporcional

**Decidido por Bill Kopp em 2026-10-30.** Bill é o único owner, trabalhador,
decisor e signatário do Percival, das aplicações MCP relacionadas e da infraestrutura
IaC da Positronic Bean Labs. Contato: `bill.kopp.dev@gmail.com`; website:
`labs.positronicbean.com` (em desenvolvimento). Positronic executa o trabalho técnico.

- Não há owner externo, transferência entre pessoas, revisão independente obrigatória
  ou aceite de terceiro a obter nesses projetos. Dependências entre repositórios são
  dependências técnicas sob o mesmo owner; registrar o artefato, a condição e o próximo
  passo, sem criar handoff/aceite duplicado.
- Uma decisão/assinatura de Bill registrada com escopo explícito vale para todos os
  artefatos e projetos nela listados. Reutilizá-la enquanto escopo, candidato, alvo e
  risco permanecerem os mesmos; pedir nova decisão somente se um desses elementos
  mudar materialmente ou se a ação tiver consequência operacional distinta.
- Preferir uma verificação suficiente e reutilizável. Repetir testes apenas quando
  código, dependência, ambiente, candidato ou risco relevante mudar, ou quando a
  evidência anterior não cobrir o critério. Não exigir validação cruzada por rotina.
- Essa simplificação remove aprovações redundantes, não critérios técnicos: marcar
  item como verificado exige evidência adequada; itens não executados permanecem
  pendentes ou são explicitamente diferidos/aceitos por Bill.
- R-12 não autoriza automaticamente publicação, deploy, mutação de runtime ou uso de
  dados reais; Bill pode autorizar uma operação concreta em um único registro claro,
  incluindo alvo e limites, sem repetir a mesma autorização em documentos paralelos.

### 8.7 Preflight do teste local AgentMail no Percival (2026-11-01; snapshot pré-pin)

- Bill solicitou atualizar o gateway Percival e piná-lo no MCP AgentMail local para
  teste manual pela UI. O alvo observado é o Compose local `nanobot`; não houve
  publicação, deploy nem alteração de runtime nesta preflight.
- O gateway em execução é `percival-gateway:0.1.0-4e947c3`, image ID
  `sha256:c62a5203209f92b613758a816c315ecac1930c0a2ef0b0623ccbe923153c1abe`;
  o broker em execução permanece em `sha256:1d90f1357345e85acc55ddca3bc6b7ba35d41a1c59a7664b80958f90c579295e`.
  O checkout Percival está limpo no commit `e4630dc46c1ecce9081349d6bfd4a9dd126566c2`,
  que inclui suporte a secrets de app por arquivo ainda ausente do gateway ativo.
  **[Corrigido em 2026-11-30]** Este é um snapshot de 2026-11-01. O gateway em
  execução na auditoria estava na revision `2e7d7f74` (`sha256:c84f8845dee3…`), e
  o checkout local estava em `558370f4`. Ver §8.13.
- O MCP AgentMail da Percival continua pinado em
  `sha256:e104ac7549510d4fff5c103c66f60ddc105b297dc4ee430801cd0bb6e1ecc104`.
  O candidato local novo, source tree `b89a97f866714878d328abdc0bdc9111f9d79858`,
  é `sha256:ccf56dbe83f91efb1411f381b5de17d4a9673721b58584212d52f74deb87196c`;
  Trivy 0.76.1 reportou zero vulnerabilidades e o conformance offline de MCP passou.
- Para o gateway, `tests/mcp_docker`: 121 passaram; Vitest
  `webui/src/tests/mcp-containers.test.tsx`: 19 passaram. O primeiro build de
  `e4630dc` revelou 7 HIGH em `pypdf 6.21.2`; `uv.lock` foi atualizado para 6.21.4
  (fix indicada pelo scanner) e gerado candidato de worktree
  `percival-gateway:0.1.0-e4630dc-f3-b6199c3bb410`, image ID
  `sha256:694d1b785844c65f67f1c0b14d1e6e8630fea87cf2360a7940f3418b13c1b79d`.
  Smoke offline retornou `0.1.0`; varredura nova não reporta mais `pypdf` vulnerável.
- Para remover caminhos de exploração de `CVE-2026-9538` e `CVE-2026-8458`, o
  Dockerfile agora exclui o parser Perl `Archive::Tar` e os helpers Git que carregam
  libcurl (`git-http-fetch`, `git-http-push`, `git-imap-send`, `git-remote-ftp[s]`,
  `git-remote-http[s]`). Git local continua disponível; transports remotos HTTP/FTP
  via Git ficam indisponíveis nessa imagem. Verificações no candidato endurecido
  confirmaram os arquivos removidos, `git --version` funcionando e nenhum executável
  instalado ligado a libcurl. O container isolado manteve UID 1000 e zero capacidades
  efetivas. Candidato atual:
  `percival-gateway:0.1.0-e4630dc-f3-4ddbd3bacec0`, image ID
  `sha256:2ef398971ec5effc90a11dd298530a23ffc82a8726ae379ab99531bca980a3d0`,
  source-diff SHA-256 `4ddbd3bacec0d9125e73e1abf10302438c02b442c8ead4c399f042798d7cf778`.
  Trivy 0.76.1 ReportID `01a19731-e6a5-7f36-98d0-aa37bd987d31` ainda reportou CVEs
  por metadados dos pacotes Debian; para `CVE-2026-9538` o código vulnerável foi
  removido, e para `CVE-2026-8458` não restou consumidor ELF instalado. Bill aprovou
  um VEX PURL/image-ID-scoped com 17 declarações, limitado a este teste local, em
  `/home/bill/.positronic/runtime/tmp/opencode/percival-gateway-e4630dc-f3-4ddbd3bacec0-openvex-owner-approved.json`
  (SHA-256 `72e3b116b4d206b430578a3976019a226aeed407acab9f3f2dd00f7c62e25151`).
  Trivy com esse VEX (ReportID `01a19737-9ab2-75bd-b68d-c092d5d66ee4`, SHA-256
  `a6a85fc30ae9aadd3171cfd5b52542e1b586aa5e3a983db5a2214c3b0033793f`) classifica
  todos os registros HIGH/CRITICAL como `fixed`, sem HIGH/CRITICAL afetado ou
  `fix_deferred` restantes. Debian Security Tracker mantém Trixie vulnerável/adiado
  para parte dos pacotes; não havia versões corrigidas nos índices consultados para
  `20261101T000000Z`. A fonte upstream curl classifica `CVE-2026-8458` como Low,
  divergindo do HIGH escolhido por Trivy. A aprovação do VEX não autoriza release,
  publicação ou uso fora deste teste local.
- **Deploy local do core concluído em 2026-11-01:** Compose recriou gateway e broker
  em conjunto, com `--no-build --pull never`, usando o override
  `/home/bill/.positronic/runtime/tmp/opencode/percival-agentmail-test-4ddbd3b.compose.override.yml`.
  O gateway ativo é o candidato `sha256:2ef398971ec5effc90a11dd298530a23ffc82a8726ae379ab99531bca980a3d0`
  (source `e4630dc`, diff `4ddbd3bacec0`); broker preservado em
  `sha256:1d90f1357345e85acc55ddca3bc6b7ba35d41a1c59a7664b80958f90c579295e`.
  Health HTTP retornou `ready: true`; ambos containers estão `healthy`; `nanobot
  mcp-docker doctor` confirmou broker, token, transporte e política do host. O deploy
  usa deliberadamente o override local de Engine 29.9.2; não prova compatibilidade com
  o gate Engine 27.x. O gateway anterior e seu override de rollback continuam retidos.
- **Estado na preflight:** a inspeção pós-deploy daquele momento confirmou que Percival executava
  AgentMail no pin A `sha256:e104ac7549510d4fff5c103c66f60ddc105b297dc4ee430801cd0bb6e1ecc104`;
  o candidato B `sha256:ccf56dbe83f91efb1411f381b5de17d4a9673721b58584212d52f74deb87196c`
  está local. A mutação deve ocorrer pela UI/API autenticada do manager Percival; esta
  interface não possui sessão autenticada para essa operação. Não editar
  `~/.nanobot/config.json`. Bill precisa selecionar/pinar B pela UI; então verificar
  `initialize`, `tools/list` e uma chamada segura (`mail_get_status`) antes do teste real
  pela UI. O pin foi atualizado depois, conforme §8.9, e o teste funcional foi registrado
  em §8.10.

### 8.8 Auditoria de containers antes da pinagem AgentMail (2026-11-01)

- Esta é a fotografia imediatamente anterior à atualização manual do pin; o estado
  AgentMail e a contagem pós-pin estão reconciliados no §8.9.
- Leitura somente leitura de `docker ps` + `nanobot.mcp_docker.inventory` encontrou
  14 containers ativos: 2 do core Compose, 6 MCPs do owner Percival e 6 MCPs do owner
  Positronic. A captura enviada mostra 13 linhas: falta nela
  `positronic-mcp-weather-9026e7f83287`, que está ativo agora usando
  `sha256:680872039a8f530f7feb53610478087c5271d5a5aec451c1f668f799e0e8a0ee`.
  Se a captura pretendia ser a lista completa, ela está desatualizada por esse container.
- O gateway Percival está saudável no novo image ID `sha256:2ef398971ec5effc90a11dd298530a23ffc82a8726ae379ab99531bca980a3d0`; o broker está saudável em
  `sha256:1d90f1357345e85acc55ddca3bc6b7ba35d41a1c59a7664b80958f90c579295e`.
  A única publicação do core é loopback: `127.0.0.1:8765` e `127.0.0.1:18790`.
  `nanobot mcp-docker doctor` passou. Containers MCP stdio aparecem `running` sem
  healthcheck; isso não equivale, por si, a `initialize`/`tools/list` ou chamada MCP.
- Há dois servidores AgentMail distintos e pertencentes a managers diferentes:
  Percival (`percival-mcp-agentmail`) continua no pin antigo
  `sha256:e104ac7549510d4fff5c103c66f60ddc105b297dc4ee430801cd0bb6e1ecc104`; Positronic
  (`positronic-mcp-agentmail-2fcc7d4fcd4c`) está em
  `sha256:636909633313299046313aea6bd904589371d4b73c43422763e2cb1a69a80928`. O candidato
  novo para Percival (`sha256:ccf56dbe83f91efb1411f381b5de17d4a9673721b58584212d52f74deb87196c`)
  está local, mas ainda não roda em nenhum container.
- A auditoria de mounts mostra quatro MCPs Percival (AgentMail, Deep Research, OSM e
  Weather) com bind R/W da raiz do host em `/host`, além de mounts host relacionados;
  Notes e Khan Calendar têm apenas os diretórios de dados respectivos como R/W.
  Esse acesso amplo é uma exposição importante e consistente com a configuração atual
  do broker Percival; a auditoria não alterou os perfis. As instâncias Positronic têm
  mounts de secrets redigidos pelo inventory e não foram modificadas.

### 8.9 Pin AgentMail atualizado pela UI do Percival (2026-11-01)

- Bill informou que atualizou o pin pela UI. As capturas fornecidas mostram o estado
  anterior em `sha256:e104ac7549510d4fff5c103c66f60ddc105b297dc4ee430801cd0bb6e1ecc104`
  e o novo em `sha256:ccf56dbe83f91efb1411f381b5de17d4a9673721b58584212d52f74deb87196c`;
  ambas exibem MCP connected, Docker state running, gateway intent running, enabled yes
  e 24 tools observadas.
- Verificação independente pós-pin: `docker ps` e inventory Percival confirmam o
  container `percival-mcp-agentmail` rodando exatamente em
  `sha256:ccf56dbe83f91efb1411f381b5de17d4a9673721b58584212d52f74deb87196c`, owner
  `percival`, `server-id=agentmail`; instance ID `606f4989-5677-48f2-a23c-3f398ba1d73e`.
  O pin Positronic permanece separado e inalterado em
  `sha256:636909633313299046313aea6bd904589371d4b73c43422763e2cb1a69a80928`.
- A configuração mostrada na UI ainda indica bridge network, Full host access e 3
  variáveis de ambiente. O profile de mount não foi alterado nesta operação. A atividade
  recente mostra um `update-image started` e dois eventos `committed`; a duplicação de
  evento é consistente com a anomalia de auditoria já registrada em E2 e não é tratada
  como duas mutações distintas.
- O resultado do teste funcional real relatado por Bill está em §8.10.

### 8.10 Teste funcional do AgentMail pelo Percival (2026-11-01)

- Bill reportou o teste após a pinagem manual, usando referência
  `PCT-20261101T132909Z-7c1e`. O teste fez leituras limitadas (status, versão, inbox
  info, até 5 mensagens/threads/drafts), sem ler corpos preexistentes nem expor dados
  pessoais. `mail_get_status`: `online`, `api_reachable=true`, `api_error=null`,
  latência reportada de 264 ms; versão 0.4.0, Python 3.12.15.
- A única escrita foi um email de teste ao próprio owner, sem CC/BCC/anexos, enviado
  uma vez e sem retry. A leitura do `message_id` confirmou assunto/referência e label
  `sent`; `mail_get_thread` reportou `message_count=1`. Nenhuma falha foi reportada.
  Isso é evidência de funcionamento do MCP e acesso ao provider real naquele teste,
  não de todos os fluxos de email nem do timeout numérico do broker.
- O relatório de teste não verificou o image digest durante a sessão. O inventory
  independente pós-relato confirmou o container ativo `percival-mcp-agentmail` em
  `sha256:ccf56dbe83f91efb1411f381b5de17d4a9673721b58584212d52f74deb87196c`; o pin
  Positronic permaneceu separado. As capturas de UI mostram MCP connected/running e
  24 tools observadas.
- **Riscos/pendências preservados:** a UI mostra Full host access, bridge network e
  3 environment variables; o inventory confirma mounts R/W da raiz do host. Isso não
  corresponde ao perfil AgentMail stateless sem binds definido em A-006. A-007 passou
  quanto ao health autenticado e conectividade, mas o timeout numérico não foi
  registrado. A-008 passou funcionalmente, mas as capturas não demonstram que as
  variáveis são referências `*_FILE` read-only. Nenhum valor de segredo foi registrado.
  A anomalia de dois eventos `update-image committed` para um `started` permanece
  registrada como discrepância de audit, sem inferir mutações duplicadas.

### 8.11 Follow-up S2-DR — transporte longo e resource templates (2026-11-01)

- O relatório read-only do owner no Percival, após pinagem da imagem Deep Research
  `sha256:b44a6a6e4fe9a80e44111c77732be1f2154a0744085ded92ed80de58045413aa`,
  confirma que `research_deep` ainda expira em 30 s sem ID. O gateway e o broker
  ativos continuaram nas imagens anteriores; pinagem apenas do MCP não altera o
  cliente. A inspeção do código identificou três limites: default gerenciado de
  `MCPServerConfig` em 30 s, leitura HTTPX Streamable em 30 s e espera do broker
  de 18 s por linha. O servidor define deadline interno default de 90 s; o
  override efetivo não foi inspecionado. O relatório informa que o prompt do
  servidor descreve pesquisas de 30–120 s.
- A-010 foi ampliada diante desse requisito observado. O gateway candidato
  configura 180 s para Deep Research e HTTPX 190 s. O broker candidato aplica um
  deadline total de 150 s a `tools/call`/`resources/read`, mantém 18 s para
  métodos curtos, descobre/filtra `resources/templates/list` e autoriza leitura
  apenas para templates simples anunciados. O gateway registra cada template
  como tool read-only. Uma leitura do recurso pode iniciar nova pesquisa em
  cache miss; ler somente tópico sabidamente cacheado após `research_deep`
  bem-sucedido, nunca como retry após timeout.
- Testes locais: `tests/mcp_docker/test_broker.py`, `test_contract.py`,
  `tests/tools/test_mcp_tool.py` e `tests/agent/test_mcp_transient_retry.py`:
  **272 passed**; **[Corrigido em 2026-11-30] — a contagem não reproduz: em
  `558370f4`, com exatamente esses quatro arquivos, são 227 passed** (53 + 25 +
  120 + 29). Ruff nos arquivos alterados passou; BasedPyright dos módulos
  gateway/broker: **0 errors, 0 warnings**. Suíte completa Nanobot neste QA,
  antes do refinamento final do reader: **8.795 passed, 61 skipped, 7 failed**.
  Seis falhas decorreram de dependências opcionais ausentes (`nh3`, `bun`/`npm`,
  `npx`); a falha restante de read timeout no teste remote-proxy passou isolada.
  `ruff check .` também passou. O executor local não fez chamadas a provedores;
  as buscas rápidas no plano local S2-DR §6.4 são resultados reportados pelo owner.
- Candidatos F2 de worktrees dirty; gateway/broker foram aplicados ao runtime
  local de teste via Compose, sem alterar configuração manager nem pin MCP:
  - gateway `percival-gateway:0.1.0-26cad20-f2-7de42eb44f4e`, image ID
    `sha256:ba98f612aabbfe0c2a7d9454a55ace2e2f01827a6f713eac1bc2eb285d115b79`;
  - broker `percival-mcp-broker:0.1.0-26cad20-f2-7de42eb44f4e`, image ID
    `sha256:5f449a092238634323ea735937e6ea0cec85b81f8a38318cbf9eb7599b7ddf0f`;
  - Deep Research docs/description refresh
    `percival-deep-research:3.0.1-09c3903-f2-8e267db4bd7f`, image ID
    `sha256:feecce7c7575da94a6673cbb30440ee17a74164999c35086641f7096ce305629`.
- O candidato Deep Research passou conformance stdio (UID 1000, cinco tools) e
  probe sintético de timeout em 2 s (resposta explícita em 2,257 s, exit 0).
  Trivy 0.76.1/DB `2026-11-01T13:02:34Z`: 0 vulnerabilidades nessa imagem. Os
  findings de vulnerabilidade do gateway/broker candidatos são idênticos aos das
  imagens ativas, sem entradas novas ou removidas. O scan do gateway ainda tem
  quatro Critical e 80 High, incluindo entradas antigas do OpenSSH; seguem sem
  adjudicação, e a comparação não os resolve.
- Pós-Compose, `docker inspect` confirmou gateway `sha256:ba98f612aabbfe0c2a7d9454a55ace2e2f01827a6f713eac1bc2eb285d115b79`
  e broker `sha256:5f449a092238634323ea735937e6ea0cec85b81f8a38318cbf9eb7599b7ddf0f`,
  ambos `healthy`. **[Corrigido em 2026-11-30]** Este par é o de 2026-11-01; o
  runtime em execução na auditoria estava na revision `2e7d7f74`. Ver §8.13.
  Smoke MCP read-only através do gateway conectou ao Deep
  Research b44a, antes da pinagem final: 5 tools nativas, 4 prompts e 1 wrapper
  de template; não chamou
  ferramentas de pesquisa nem `resources/read`.
- O owner pinou depois a imagem `sha256:feecce7c7575da94a6673cbb30440ee17a74164999c35086641f7096ce305629`;
  `docker ps` e inspect confirmam o container correspondente em execução,
  revision `09c3903`. Não foi feito V-PILOT após essa pinagem.
- **Estado:** gateway/broker foram atualizados via Compose e ambos estão healthy;
  configuração, env, mounts e perfil não foram alterados. O MCP
  `feecce…` agora está pinado. O owner também reportou `INFERENCE_API_KEY` legível na
  configuração, `allowRemoteAdmin:true` e mounts host RW amplos. Nenhum segredo
  foi acessado ou copiado; A-009/R-01 permanecem. Não promover/publicar estes
  core images até a triagem apropriada. Fechar a issue somente após o V-PILOT
  obter ID real, getters e relatório.

### 8.12 Teto de memória do broker e dos contêineres MCP (2026-11-30)

**Decisão do owner (Bill Kopp, 2026-11-30):** elevar o limite do gateway para
2 GiB com reserva de 500 MB e fechar `memory.max = max` nos contêineres MCP.
Executado por Positronic neste checkout.

**Diagnóstico que originou a decisão.** A inspeção read-only do daemon mostrou
que o único limite de memória do stack era o literal `memory: 1G` em
`docker-compose.yml`, aplicado pelo daemon via cgroup v2 (`memory.max =
1073741824`, `memory.low = 268435456`, `memory.swap.max = 1073741824`,
`memory.peak = 317120512`, `oom_kill 0`). Nenhuma imagem declara limite: uma
imagem não pode limitar o contêiner criado a partir dela. Os 9 contêineres MCP
— gerenciados pelo broker e mais os de runtime Positronic — rodavam com
`memory.max = max`, ou seja, herdavam a RAM inteira do host; o broker, que é o
único componente com o socket Docker em `rw`, também era ilimitado. O
`pblabs-mcp-app.schema.0.2.json` já declarava `resources.memory_mb`/`cpus`, mas
nenhum código Python consumia o bloco e o `_spawn` não emitia `--memory`.

**Implementação:**

- `nanobot/mcp_docker/resource_policy.py` (novo): teto do broker, lido de
  `PERCIVAL_MCP_MEMORY_LIMIT_MB` (default 1024 MiB). `SpawnResourcePolicy.effective`
  resolve o limite efetivo; um perfil declarado só pode **reduzir** o teto —
  pedir mais memória ou mais CPUs que o host tem é rejeitado, porque metadado
  de catálogo não concede privilégio. `docker_args` emite `--memory` e
  `--memory-swap` com o mesmo valor, o que desabilita swap no contêiner: um MCP
  que excede o teto morre sozinho, sem empurrar o host para swap.
- `nanobot/mcp_docker/contracts.py`: novo `SpawnResources`. `DockerHostConfig`
  **não** foi alterado — a forma serializada do schema 1 permanece a mesma.
- `nanobot/mcp_docker/catalog.py`: o bloco `resources` do manifest passa a ser
  lido para `CatalogApp.resource_limits`. O schema não foi tocado: seu hash é
  fixado pelo snapshot do catálogo no repositório `pblabs-mcp-index`.
- `nanobot/mcp_docker/broker.py`: `_spawn` aplica os flags e **exige** que o
  daemon os honre (`HostConfig.Memory`/`MemorySwap`/`NanoCpus`), falhando
  fechado; `_start_stopped` recusa retomar contêiner sem limite, que é o caso
  dos contêineres criados antes do teto; o perfil declarado é reidratado a
  partir do `HostConfig` do próprio contêiner, que é o registro do que foi
  aplicado.
- `nanobot/mcp_docker/service.py`: o perfil declarado chega ao broker na ação
  `install` e **não** é persistido; `tools.mcpDocker` schema 1 mantém a forma
  histórica.
- `docker-compose.yml`: gateway `memory: 2G`, reserva `500M`.
  `docker-compose.mcp-broker.yml`: broker `memory: 512M`, reserva `128M`, e
  `PERCIVAL_MCP_MEMORY_LIMIT_MB` com default explícito.

**Evidência (neste checkout):** `pytest tests/mcp_docker/` — 139 passed.
`ruff check .` passou. `basedpyright nanobot` — baseline do tree limpo e tree
alterado ambos em 1564 erros, sem qualquer erro novo ou removido (os 1564 são
dependências opcionais de canal ausentes neste ambiente; o módulo
`nanobot/mcp_docker/` fecha em 0 erros). Testes novos: teto aplicado no spawn e
recusa de contêiner sem limite; perfil declarado reduz o teto e um perfil
maior é rejeitado; forma do schema 1 preservada com o perfil em trânsito;
manifesto com e sem `resources`.

**Estado e limites desta execução:** é alteração de produto no caminho de
spawn do broker, sujeita ao gate do Stage-2; não é mudança de runtime. Nenhuma
imagem foi construída, publicada ou promovida, e nenhum contêiner foi
recriado — os MCPs em execução seguem sem limite até um `update-image`/
`restart` explícito, e o `_start_stopped` passa a recusar contêiner legado
sem limite, o que força a recriação sob a política atual. Nenhum manifesto
publicado declara `resources` hoje; o caminho existe e está testado, mas o
efeito imediato do teto vem do valor de deployment do broker. A decisão do
owner sobre reativar os contêineres em execução, sobre a nota de memória do
WebUI e sobre o `memory.high` (não exposto por Compose nem por `docker
update`) permanece em aberto.

### 8.13 Auditoria de issues e planos e plano de remediação (2026-11-30)

Uma auditoria de todo o conteúdo de `docs/issues/` e `docs/plans/` foi executada
contra o estado real do código em `558370f4`, com inspeção read-only do daemon
local, do workspace IaC (`0cf089b`) e do índice `pblabs-mcp-index` (`df0828f`),
e consulta read-only ao GitHub Actions. Relatório completo em
[docs/audits/2026-11-30-issues-and-plans-audit.md](../audits/2026-11-30-issues-and-plans-audit.md).

**Veredito da auditoria.** Nenhuma ação foi refutada: não há alegação de
implementação que o código contradiga. As divergências são de evidência
desatualizada, de lacuna objetiva e de instabilidade de gate não registrada. A-001,
A-003, A-005 e A-006 confirmadas; A-002, A-004, A-007, A-008, A-009, A-010,
A-011, A-012 e S2-NB-X01 parciais; S2-NB-X02 não verificável neste checkout. O
guia de ações do owner está executado.

**Achado de causa para a issue da WebUI.** A issue permanece aberta e a auditoria
localizou no código o mecanismo compatível com o sintoma relatado: a observação
de um servidor adquire o mesmo `server.lock` retido por até 150 s durante uma
`tools/call` (`broker.py:715` e `broker.py:73-104`), sem timeout, e o cache de
10 s só é consultado depois de adquirir o lock (`broker.py:715-720`). O cliente
WebUI aborta em 20 s (`webui/src/lib/api.ts:54`) antes do cliente do broker
(30 s, `nanobot/mcp_docker/client.py:55`), e `DockerMcpService.list()` observa
os servidores em sequência (`nanobot/mcp_docker/service.py:108-125`).

**Achado de instabilidade do gate remoto.** Dos 10 últimos runs agendados, 6
falharam no job `MCP Docker broker smoke (Engine 27.5.1)`, o gate que sustenta
A-002 e A-010; em 3 deles a assinatura é `409 Conflict` em
`POST /mcp/f2weather`, originado da chave de requisição em voo
`(server_id, Mcp-Session-Id, request_id)` (`broker.py:78-84`) colidir entre
connects concorrentes disparados pelo hot reload após mutação
(`settings_routes.py:451,544,560`). Não há run desde 2026-11-11, com Actions
habilitado e workflow `active`. O caminho de CI também relaxa o gate de Engine
(`scripts/percival-f2-docker-smoke.sh:52,70,78`), contrariando o critério de
A-002. Os 4 commits locais, inclusive o §8.12, nunca foram enviados.

**Afirmações deste tracker que não reproduzem mais.** A contagem de "272
passed" do §8.11 é 227 com exatamente os quatro arquivos nomeados; E22 afirma
que os seis manifests usam `manifest-approved` e o `AgentMail` está em `draft`;
o "bundle P0-C completo ainda não existe" foi implementado na IaC
(`scripts/bundle.py`); o índice e a IaC passaram a ter remote; o cabeçalho §1 e
o runtime registrado em §8.7/§8.11 estão desatualizados. A lista completa está
em §4.2 da auditoria.

**Encaminhamento.** O plano de execução dos achados é o
[plano de remediação da auditoria](03-2026-11-30-audit-remediation-plan.md), com 28
itens em 6 lotes e 8 decisões reservadas ao owner. Este tracker permanece o
registro mestre da campanha e o lugar de decisão e evidência; o plano de
remediação é subordinado e não o substitui. Nada foi executado nesta auditoria:
nenhum arquivo de runtime alterado, nenhuma imagem construída ou publicada, e
nenhuma decisão de owner antecipada.
**[Corrigido em 2026-11-30]** A afirmação "nenhuma decisão de owner antecipada"
vale para esta auditoria. **D-2 e D-3 foram decididas pelo owner** em 2026-11-30 e
registradas nos itens 27 e 28 de §8.3, com a implementação correspondente em §8.14.

#### Revisão conjunta dos três documentos de plano (2026-11-30)

Uma segunda passagem, conjuntos sobre `docs/plans/`, `docs/issues/` e o tracker,
buscou redundância e incoerência de escopo entre os quatro documentos vivos: o
tracker, o [guia do owner](02-2026-10-29-stage-2-owner-actions-guide.md), o
[plano de remediação](03-2026-11-30-audit-remediation-plan.md) e a
[issue da WebUI](../issues/closed/2026-11-01-mcp-docker-ui-status-load-error.md).
**[Corrigido em 2026-11-30]** Bill Kopp fechou essa issue por decisão do
operador e ela foi movida para `docs/issues/closed/`.

**Redundâncias encontradas.** O guia do owner mantinha uma §1 que registrava o
gate de CI remoto como reconciliado em 2026-10-30, quando a auditoria mediu o
oposto; a §2 do guia repetia, com hashes de imagem, o que o tracker já registra
em §8.9/§8.10/E27; a §3 do guia mantinha uma lista própria de decisões já
tomadas que duplicava §8.3 deste tracker; a §5 do guia e a §7 do plano de
remediação repetiam a política de escopo que este tracker já é a fonte; e a
issue da WebUI mantinha "causa ainda não determinada" e uma lista de investigação
que o Lote 1 do plano de remediação já executa como itens rastreáveis.

**Divisão fixada.** Cada documento tem um papel e nenhum tem dois: o **tracker**
é o registro mestre de decisão, evidência e estado por ação; o **guia do owner**
tem apenas ações que exigem conta, organização, política ou decisão dele; o
**plano de remediação** tem os itens de execução técnica, com as decisões
pendentes apontadas para o tracker; a **issue** guarda o defeito e seus critérios,
e aponta para o plano em vez de duplicar a investigação. A regra de escalonamento
ficou explícita: a decisão pendente fica no plano e, quando tomada, é registrada
uma única vez em §8.3 deste tracker.

**Movimentações e correções aplicadas nesta revisão.**

- **W-11 (agenda de CI parada) saiu do plano de remediação** e passou a morar no
  guia do owner §1.4: a verificação de quota, faturamento e política de
  organização exige acesso do owner, que o executor técnico não tem. O item
  permanece listado no plano, marcado como movido, e a dependência com o Lote 3
  continua explícita.
- **A §1 do guia foi reaberta** com o estado medido em 2026-11-30 (último run
  verde `43009954018`; 6 de 10 agendados vermelhos; nenhum run desde 2026-11-11;
  4 commits locais não enviados) e ganhou a seção de ação do owner. A
  reconciliação de 2026-10-30 foi preservada como histórico.
- **Narrativa histórica do guia comprimida:** §2 (manager) agora resume o
  resultado e aponta para §8.9/§8.10/E27; §3 (contratos) aponta para §8.3 deste
  tracker em vez de manter a lista própria de decisões; §6 deixou de ser um
  modelo de retorno para uma rodada que já terminou e passou a listar o que
  resta com o owner.
- **Afirmações defasadas corrigidas, sem apagar a evidência histórica:** o
  cabeçalho §1 deste tracker (revisão 2.2); o estado do índice e da IaC (§6,
  E7, E22, §8.2 E1/E5, §8.3 itens 19 e 26 e as pendências técnicas); a contagem
  "272 passed" do §8.11 (227 passed reproduzido com os mesmos quatro arquivos);
  o par de runtime de §8.7 e §8.11 (a revision real era `2e7d7f74`). Cada
  correção é marcada no ponto original com `[Corrigido em 2026-11-30]` e o valor
  verificável.
- **W-25, W-26 e W-28 passam a concluídos** no plano de remediação; W-25 ficou
  fechado porque as oito afirmações da §4.2 da auditoria foram corrigidas neste
  passe.
- **Issue da WebUI atualizada** com a causa provável identificada pela auditoria e
  com ponteiro para W-01…W-05; ela **continua aberta**, porque os critérios de
  resolução ainda não são verificados.

**Sequência de execução numerada.** Os três documentos de plano receberam um
prefixo numérico no nome do arquivo, indicando a posição na sequência de
execução definida na §1.1: `closed/01-2026-10-27-stage-2-remediation-plan.md` (este
tracker, registro mestre), `02-2026-10-29-stage-2-owner-actions-guide.md`
(ações do owner, em paralelo com o passo 03) e
`03-2026-11-30-audit-remediation-plan.md` (execução técnica). O prefixo indica
a ordem de leitura e acionamento dos documentos, não a ordem interna de cada
um. As exceções do `.gitignore` e todas as referências — `AGENTS.md`,
`.positronic/PROJECT.md`, os três documentos, a issue e a auditoria — foram
atualizadas para os novos caminhos.

*Pendência cross-repo:* o workspace IaC tinha três links para este tracker
(`docs/plans/2026-10-26-iac-v1-general-plan.md` e
`docs/plans/2026-10-27-iac-v1-stage-2-remediation-plan.md` da IaC). Eles foram
corrigidos localmente para o novo caminho, mas o commit da IaC é uma operação
separada, neste repositório. A linha S2-NB do plano coordenador da IaC também
carrega valores desatualizados já corrigidos aqui — a contagem "272 passed" e
o par de runtime antigo — e reconciliá-la é a mesma sincronização.

Nenhum arquivo de runtime foi alterado, nenhuma imagem foi construída ou
publicada, nenhum contêiner foi recriado e nenhuma decisão de owner foi
antecipada. As correções de registro não substituem evidência: a causa da parada
da agenda de CI (W-11) continua **não investigada** e as oito decisões D-1…D-8
continuam pendentes do owner.
**[Corrigido em 2026-11-30]** Esta frase vale para o **passo de reconciliação dos
documentos**. Na mesma data, **D-2 e D-3 foram decididas pelo owner** e
registradas nos itens 27 e 28 de §8.3; a implementação e a evidência estão na
§8.14. As demais seis decisões seguem pendentes.

### 8.14 Reconciliação com o estado real do código (2026-11-30)

Esta seção registra o estado real do checkout, medido por execução, e substitui a
suposição de que o worktree estava limpo. É **evidência**, não decisão: as decisões
continuam em §8.3 e os itens executáveis no
[plano de remediação](03-2026-11-30-audit-remediation-plan.md).

**Estado do checkout.** Na medição inicial, HEAD era `c60fe27c` (`docs(plans):
number the plan files by recommended execution sequence`), **6 commits à frente de
`origin/main`** (`c60fe27c`, `bc8c3aeb`, `558370f4`, `9d48c9c8`, `73cfe894`,
`25fc908b`) — nenhum enviado. O worktree carregava **24 arquivos modificados e 1
arquivo novo não rastreado** (`tests/mcp_docker/test_broker_observation.py`), com
~1.024 linhas adicionadas. Nada disso havia sido commitado, enviado, publicado ou
executado em runtime. O código foi commitado localmente nesta revisão, junto com
a documentação; **não houve push**, e nenhuma imagem foi construída ou publicada.

**O que o worktree implementa.** Mapeamento medido contra o código, não inferido
do plano:

| Item | Implementação verificada | Onde |
|---|---|---|
| W-01 | cache consultado **antes** de adquirir `server.lock`; aquisição limitada a 10 s; snapshot obsoleto marcado (`observationStale`, `observedAt`); lista observa os servidores concorrentemente sob orçamento total de 15 s | `broker.py:791-821`, `broker.py:758-789`, `service.py:187-230` |
| W-02 | falha classificada em 5 classes (401, timeout, 5xx, transporte, resposta inválida), cada uma com mensagem própria; o snapshot anterior permanece visível e marcado como desatualizado | `webui/src/lib/api.ts:835-866`, `McpContainersPage.tsx:51-66` |
| W-03 | rota isola a falha do manager: `DomainError` mantém seu status, `BrokerUnavailableError` → 503, `BrokerRejectedError`/`BrokerError` → 502, com `{error:{reason,message}}` sanitizado | `settings_routes.py:420-434` |
| W-04 | regressão de contenção: cache fresco sem lock, snapshot obsoleto com lock ocupado, `unknown` sem cache, chamada seguinte ainda funciona, orçamento dentro do budget do browser | `tests/mcp_docker/test_broker_observation.py` (5 testes) |
| W-06 | `initialize` fora da deduplicação de "request already in flight" | `broker.py:87-94` |
| W-07 | colisão residual responde **200 com erro JSON-RPC `-32000`**, em vez de 409 | `broker.py:130-134`, `broker.py:1283-1290` |
| W-08 | sessão atribuída pelo broker antes da admissão; id estável por conexão | `broker.py:1199-1207` |
| W-14 | `tools/list` paginado por `nextCursor`; cursor repetido é rejeitado | `broker.py:639-666` |
| W-15 | falha de transporte propagada; "capacidade ausente" continua ausente | `broker.py:708-724` |
| W-16 | `subprocess.TimeoutExpired` no encerramento do attach marca `transport_uncertain` | `broker.py:612-621` |
| W-17 | `recover` recusa por ownership **antes** de gravar o store | `broker.py:996-1006` |
| W-18 | `_start_stopped` aplica o predicado completo, incluindo `instance-id` | `broker.py:257-269`, `broker.py:451` |
| W-20 | `generatedAt` em UTC no inventário | `inventory.py:283` |

**Gates medidos no worktree (2026-11-30).** Os três gates que falhavam foram
corrigidos depois da medição inicial; a tabela traz o estado **antes** e
**depois** da correção.

| Gate | Antes | Depois |
|---|---|---|
| `pytest tests/mcp_docker/ -q` | 157 passed | 157 passed |
| `bun run test -- src/tests/mcp-containers.test.tsx` | 26 passed | 26 passed |
| `ruff check .` | **falha** — `F401` `time` importado e não usado em `nanobot/mcp_docker/service.py:15` | passou |
| `basedpyright nanobot` | **8 erros novos**, todos em `nanobot/webui/settings_routes.py:413-422` | **1350 erros — o mesmo baseline do HEAD limpo**, zero novos |
| `pytest tests/ -q` (suíte completa) | 17 failed, 7472 passed, 50 skipped | **4 failed, 7488 passed, 50 skipped** — as mesmas 4 falhas ambientais do HEAD limpo, zero regressões |

Os erros de tipo eram estruturais, não cosméticos: o `Callable` injetado em
`settings_routes.py:253` era `Callable[[dict[str, Any]], Response]`, **sem o
parâmetro `status`**, embora o runtime injete `http_json_response`, que o aceita.
A correção registra o contrato real num `Protocol` (`JsonResponder`), de modo que
uma rota possa responder com status de diagnóstico. O CI roda `basedpyright` sobre
`nanobot` inteiro (`ci.yml:205`), então esse gate falharia no remoto.

**Atribuição das regressões (A/B no mesmo subset e na mesma máquina).** Antes da
correção, a diferença da suíte completa era de **3 falhas** (17 contra 14), e o
subset `tests/agent/test_loop_session_policy.py` +
`tests/cli/test_session_startup.py` + `tests/cli/test_commands.py` reproduzia a
mesma diferença: HEAD limpo = **13** falhas; worktree = **16**. As 3 adicionais
eram `test_session_worker_errors_keep_private_content_out_of_logs[runner-False|discard-False|queue-False]`:
a aserção `all(r["exception"] is None for r in errors) is private` pressupunha
que uma sessão persistente registrasse a exceção; com o default de
`SessionPolicy.log_content` em `False` (`nanobot/session/manager.py:170`),
`loop.py:1497-1499` deixa de anexá-la. **Causa raiz: a mudança de default, que é
a decisão D-2.**

**Reconciliação do teste com D-2.** A asserção antiga codificava o default
antigo como se fosse o contrato desejado. O contrato de D-2 é mais simples e foi
verificado por execução: **conteúdo chega aos logs somente por opt-in explícito**.
O teste foi reescrito para parametrizar a **política** (`transient`, `durable`,
`opt-in`) em vez de um booleano que confundia "sessão privada" com "sessão
persistente": uma sessão transitória e uma sessão persistente no default mantêm
o conteúdo fora do log, e só uma sessão com opt-in explícito anexa a exceção. O
teste foi validado nos dois sentidos: passa com o default `False` e **falha com
o default antigo** (`True`), confirmando que ele discrimina a decisão em vez de
apenas aceitá-la.

**As falhas que restam não são do worktree.** A suíte completa termina em
**4 failed, 7488 passed, 50 skipped**, e as 4 são exatamente as do HEAD limpo —
nenhuma regressão. São:

- `tests/cli/test_commands.py::test_webui_foreground_*` (3) e
  `tests/channels/test_channel_setup.py` (1) — ambiente: o build do WebUI escreve
  em `nanobot/web/dist/assets`, que é `root:root` e não gravável pelo usuário.

Na medição inicial havia ainda um quarto grupo, de 10 falhas em
`tests/cli/test_session_startup.py::test_startup_rejects_nested_sessions_before_writing_files`.
Elas falhavam igualmente no HEAD limpo e **variam entre execuções** (uma execução
limpa deu 4 falhas totais, outra deu 14), porque dependem da largura do terminal
em vigor: a asserção compara o caminho de `sessions` com a saída do Rich, que
quebra a linha conforme a largura. Com `COLUMNS=200` passa 13/13; com largura
menor e `basetemp` mais longo, falha. Não é regressão de produto.

**As duas opções reservadas ao owner foram decididas.** O worktree expressava uma
escolha; Bill decidiu em 2026-11-30 e as decisões estão registradas nos itens 27
e 28 de §8.3:

- `SessionPolicy.log_content` default `True` → `False` — **D-2**, fecha W-21;
- 409 → 200 com erro JSON-RPC — **D-3**, fecha W-07.

**Itens que permanecem abertos.**

| Item | Estado verificado |
|---|---|
| W-05 | **fechado nesta revisão.** Cache 10 s, espera de lock por servidor 10 s, orçamento da lista 15 s com até 8 workers, timeout de leitura do browser 20 s. Um snapshot sem cache, com resources e prompts anunciados, faz 4 `docker attach` (`tools/list`, `resources/list`, `resources/templates/list`, `prompts/list`). A discovery desses 4 pedidos, com transporte simulado, terminou em menos de 1 s. O teste é `test_one_snapshot_counts_one_attach_per_discovery_request` |
| W-09 | **fechado nesta revisão.** `scripts/percival-f2-docker-smoke.sh` não exporta mais `PERCIVAL_DISPOSABLE_ENGINE29`. O script e o job `mcp-broker` saem com erro se a variável estiver definida. Engine 29 continua só em `docker-compose.engine29-override.yml`. O broker sem o opt-in recusa servidor 29.x; o teste já cobre `allow_engine29=False` |
| W-10 | **fechado nesta revisão.** `scripts/percival-i2-runtime-smoke.py` está no mesmo braço de `ci.yml` que marca `docker_required` e `mcp_broker_required`, antes do braço genérico `scripts/*`. `tests/test_ci_path_filters.py` trava essa ordem |
| W-12 | **diferido por D-4**, item 30. Sem step de Trivy até os planos 02 e 03 serem executados |
| W-13 | **diferido por D-5**, item 31. Os commits locais permanecem sem push até o final da sequência |
| W-19 | **fechado nesta revisão.** O runbook §3.1.1 e o contrato do manager documentam `install -m 0444` a partir do exemplo. O loader continua a citar o modo `0444`. `test_documented_install_mode_is_accepted` recusa `0600` e aceita `0444` |
| W-20 | **fechado nesta revisão.** `generatedAt` em UTC é coberto por `test_inventory_records_generated_at_in_utc` (`2026-11-30T18:00:00+00:00`) |
| W-22 | **fechado nesta revisão.** `tests/mcp_docker/test_a011_consumer.py` executa `fixtures/a011/consumer.py` contra o `preflight.py` da IaC e um duplo de Docker: recusa o segundo writer, recusa a segunda identidade e não executa o comando recusado |
| W-23 | o ensaio A-012 continua manual; `results.json` não é versionado e não há script executável. Não foi fechado nesta revisão: o ensaio pede DinD privilegiado com gateway e broker, e não houve execução descartável |
| W-24 | **D-7 aplicada no status do manifest**, item 33: `review.status` passou a `manifest-approved`. Os `*_FILE` continuam por declarar no `server.json`, que o índice não tem |
| W-27 | **valor decidido por D-6**, item 32: 2 GiB normais e 2,5 GiB de pico no compose de deploy da IaC, quando esse compose existir. O compose do produto em execução não muda |

**Estado do gate remoto — sem alteração.** O último run verde é `43009954018`
(2026-11-11, SHA `2e7d7f74`); 6 dos 10 últimos agendados falharam no job
`MCP Docker broker smoke (Engine 27.5.1)`; não há run desde 2026-11-11, com Actions
habilitado e workflow `active`. **W-09 é o que mantém esse job vermelho**; W-06
elimina a colisão que hoje o derruba. Nada desta revisão altera o gate remoto:
o código foi commitado localmente e **não foi enviado**.

**Ordem de retomada sugerida.** (1) ~~registrar D-2 e D-3 em §8.3~~ — **feito**,
itens 27 e 28; (2) ~~corrigir os gates quebrados~~ — **feito**: import `time`
removido, contrato do `json_response` corrigido e a asserção de
`test_loop_session_policy.py` reconciliada com D-2; (3) ~~fechar **W-05**, **W-09** e **W-10**~~ — **feito** nesta revisão, com
W-19, W-20 e W-22; **W-23** segue no plano 03; (4) push somente ao final, D-5 item 31.

### 8.15 Encerramento (2026-11-30)

S2-NB está concluído no sentido do §8.4. Cada ação A-001–A-012 e S2-NB-X01/X02
já tinha resultado local registrado nas seções anteriores, limitação aceita ou
dependência diferida. Este encerramento acrescenta as decisões de Bill nos itens
29–34 e não repete os ensaios.

Ficam explicitamente fora do que este encerramento afirma:

- nenhum push e nenhuma verificação remota nova (D-5);
- nenhum step de Trivy e nenhuma severidade escolhida (D-4), à espera dos planos 02 e 03;
- nenhuma recriação de servidor MCP (D-1);
- nenhuma decisão sobre a agenda de CI parada (D-8 / W-11);
- V-PILOT não foi repetido;
- o ensaio A-012 em DinD (W-23) não foi executado;
- o compose de deploy da IaC ainda não recebeu os 2 GiB / 2,5 GiB (D-6);
- `server.json` do AgentMail ainda não declara os `*_FILE` (D-7).

O coordenador na IaC recebe só o apontador deste encerramento. Publicação,
deploy e cutover continuam fora deste plano.
