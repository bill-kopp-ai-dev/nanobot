# Stage-2 Percival — guia do owner para destravar dependências

**Data / revisão:** 2026-11-30 / 2.0 — revisão conjunta dos documentos de plano.
**Posição na sequência de execução:** **02 de 03** — roda **em paralelo** com o
passo 03. É aqui que ficam as decisões D-1…D-8, que destravam itens do plano de
remediação, e a única ação aberta da campanha (W-11, agenda de CI).
**Para:** Bill Kopp, owner do Percival e responsável pelas decisões do produto
**Objetivo:** indicar as ações do owner necessárias para retomar os itens de S2-NB
que dependem de CI remoto, manager autenticado, contratos comuns e execução da IaC.

**Papel deste documento.** Este guia é **operacional**: contém apenas ações que
exigem conta, organização, política ou decisão do **owner**. Não é um tracker, não
decide e não é onde a evidência mora.

| Onde está o quê | Documento |
|---|---|
| Decisões, evidência, estado por ação | **01** — [tracker Stage-2](01-2026-10-27-stage-2-remediation-plan.md) — §8.3 para decisões, E1–E27 para evidência |
| Tarefas de execução técnica | **03** — [plano de remediação da auditoria](03-2026-11-30-audit-remediation-plan.md) — W-01…W-28 |
| Verificação das afirmações contra o código | [auditoria de 2026-11-30](../audits/2026-11-30-issues-and-plans-audit.md) |

A sequência completa está na §1.1 do tracker (**01** tracker → **02** este guia,
em paralelo com **03** o plano de remediação).

Este guia não concede autorização para publicação, deploy, operação em dados
reais ou mutação de runtime. As decisões já dadas nesta campanha estão resumidas
abaixo; não é necessário repeti-las.

## Resumo rápido

**As seis ações da versão 1.0 deste guia foram executadas ou superadas** — CI
remoto reconciliado, manager testado, C01/C03 aprovados, A-011 implementada na
IaC, C02 em ADR, índice criado e publicado. O registro está no tracker (§8.3,
E15, E22, §8.9–§8.11) e na auditoria §6. **Não repita nenhuma delas.**

**Há uma ação aberta:** a agenda de CI está parada desde 2026-11-11 e o job
`MCP Docker broker smoke (Engine 27.5.1)` falhou em 6 dos 10 últimos runs
agendados. Ver §1.1 para o estado medido e §1.4 para a ação — ela exige
quota/faturamento e política de organização, que só o owner enxerga.

**Oito decisões estão pendentes** (D-1…D-8) na §6 do
[plano de remediação](03-2026-11-30-audit-remediation-plan.md): recriar os
contêineres em execução sob o teto de memória, o default de `log_content`, o
contrato do 409 residual, a política de falha do Trivy na CI, o push dos commits
locais, o valor do teto no compose da IaC, a promoção do manifest do AgentMail e
a causa da parada da agenda. Cada uma destrava um item do plano; nenhuma exige
reabrir decisão já registrada.

**D-2 e D-3 precisam de atenção imediata:** o worktree do checkout já implementa
uma opção de cada uma — `log_content` com default `False` e o 409 residual como
erro JSON-RPC em HTTP 200 — **sem que as decisões estejam registradas** no
tracker §8.3. O código expressa uma escolha que ainda é do owner. Detalhe em
[tracker §8.14](01-2026-10-27-stage-2-remediation-plan.md).

Não compartilhe senhas, tokens, chaves, valores de secrets ou arquivos de
credencial no chat, neste guia ou nos artefatos de CI. Configure acesso somente
pelo mecanismo protegido do serviço correspondente.

## 1. CI remoto do Percival

### 1.1 Estado verificado em 2026-11-30

O checkout local contém `.github/workflows/ci.yml`, com o workflow `Test Suite` e
gatilhos `workflow_dispatch`, push em `main`, pull request e agenda diária
(`23 3 * * *`, `ci.yml:6`). A matriz Python já declara Python 3.12 e **Python
3.14**. O workflow também contém jobs de WebUI, TUI, build/smoke Docker e
`MCP Docker broker smoke (Engine 27.5.1)`.

O estado do gate remoto, verificado por API de Actions:

| Fato | Valor |
|---|---|
| Último run **verde** | `43009954018`, 2026-11-11, SHA `2e7d7f74` (= HEAD de `origin/main`), todos os jobs aprovados |
| Runs agendados | **6 dos 10 últimos falharam**, todos no job `MCP Docker broker smoke (Engine 27.5.1)` |
| Assinatura da falha | `httpx.HTTPStatusError: 409 Conflict` em `POST /mcp/f2weather`, em 3 deles |
| Agenda | **nenhum run desde 2026-11-11** — 0 runs em qualquer branch ou evento após `2026-11-11T12:00Z`, com Actions habilitado e workflow `active` |
| Commits locais | **6 commits à frente de `origin/main`** (`c60fe27c`, `bc8c3aeb`, `558370f4`, `9d48c9c8`, `73cfe894`, `25fc908b`), **nunca enviados** — 0 runs para qualquer um deles |
| Worktree | 24 arquivos modificados e 1 novo, **sem commit**, com `ruff check .` e `basedpyright` falhando — ver [tracker §8.14](01-2026-10-27-stage-2-remediation-plan.md) |

A reconciliação de 2026-10-30 (run #52 `startup_failure`; #64 e o agendado #65
verdes em `9735441c`; #67 `41069478879` verde em `5e6b2b68`) é **histórico**. O
gate remoto voltou a ser instável e depois parou; o aceite registrado em
2026-10-30 não vale como estado atual.

### 1.2 O que fazer: disparar a execução

1. Abra o repositório Percival no GitHub (`bill-kopp-ai-dev/nanobot`) e entre em
   **Actions**.
2. Se Actions estiver desabilitado, habilite-o para o repositório, respeitando as
   políticas da organização. Se não tiver permissão, peça-a ao administrador do
   repositório.
3. Selecione **Test Suite** → **Run workflow**; escolha `main` e inicie a execução.
   O gatilho manual está no workflow atual. Não é necessário fazer push só para
   iniciar o ensaio.
4. Abra a execução e confira o commit/ref executado e o estado de todos os jobs
   aplicáveis. Em particular, confirme `Python (latest, 3.14 + coverage)`, TUI,
   Docker e `MCP Docker broker smoke (Engine 27.5.1)`. Registre falhas e skips sem
   tratá-los como sucesso.
5. Envie o link da execução e o SHA exibido. O agente pode então comparar o resultado
   com o candidato e atualizar a evidência. Se a UI não permitir `Run workflow`, diga
   qual erro/permissão aparece; não compartilhe token.

**Aceite para a pendência:** execução remota completa no SHA pertinente, com logs e
artifacts disponíveis e resultado por job registrado. Uma execução de outro SHA é
histórico útil, mas precisa de análise de aplicabilidade; não fecha automaticamente
o gate do candidato atual.

> Um `workflow_dispatch` manual **não** prova que a agenda voltou a disparar. O
> item §1.4 é o que fecha o gate de agenda.

### 1.3 Para quem for ler o log vermelho

A falha observada é do **produto**, não do runner: o job de smoke do broker
recebe `409 Conflict` quando dois connects concorrentes colidem na chave de
requisição em voo do broker. A análise e a correção estão em
[W-06…W-08](03-2026-11-30-audit-remediation-plan.md); o caminho de CI que relaxa o
gate de Engine está em W-09. Nenhuma das duas está fechada — por isso o job
continua vermelho e intermitente.

### 1.4 Reabertura: agenda de CI parada desde 2026-11-11 (W-11)

Esta é a **única ação aberta que depende de acesso do owner** na campanha. A
investigação da causa tem duas partes: o que só o owner pode ver (conta,
organização, plano) e o que o executor técnico pode verificar (API de Actions,
estado do workflow). As duas se juntam aqui.

1. Verificar **quota e faturamento de Actions** da conta e da organização — é a
   causa mais comum de agenda silenciosamente parada.
2. Verificar **política da organização** e se alguma regra impede execuções
   agendadas ou excede o consumo allowance.
3. Verificar o **estado de inatividade do repositório** — o GitHub desabilita
   workflows agendados em repositórios sem atividade por um período prolongado.
4. Verificar a **validade do cron** no workflow (`ci.yml:6`) e qualquer evento
   de organização que possa ter suspenso o workflow.
5. Se nada disso explicar, disparar um `workflow_dispatch` manual e comparar: a
   agenda está morta ou o runner é que está indisponível?
6. **Registrar a causa** no tracker Stage-2, com o que foi verificado e o que
   foi descartado.

**Aceite:** um run agendado dispara e conclui; a causa está registrada no tracker.

**Se a causa for uma decisão de política** (plano, quota, organização), ela sobe
para a lista de decisões do plano de remediação (D-8) e é registrada uma única
vez em §8.3 do tracker.

**Limites:** este item autoriza diagnóstico e restauração da agenda. Não
autoriza alteração de código, de workflow ou de configuração do repositório, nem
publicação — o push dos commits locais é D-5, e a correção do job vermelho é
W-06…W-09.

## 2. Acesso autenticado ao manager Percival

**Estado: executado.** O teste manual que estava adiado foi retomado e
registrado no tracker (§8.9, §8.10 e E27). Este item não está pendente; o que
resta são duas pendências residuais, registradas abaixo.

### Onde está

O manager é uma página integrada ao Percival WebUI, chamada **Contêineres MCP**,
acessível pela barra lateral ou por **Configurações → Apps**. A rota da página é
`#/mcp-containers`; na instalação Compose local padrão, o endereço é
`http://127.0.0.1:18790/#/mcp-containers`. Não há um servidor MCP independente nem
uma ferramenta de chat chamada "Percival Native MCP Manager" para instalar.

A página chama a API autenticada do próprio gateway
(`/api/settings/mcp-docker/list`). Ao abrir, e depois a cada 30 segundos, ela
carrega a intenção/configuração salva, consulta o broker para observar Docker e
faz handshake MCP (`initialize` e `tools/list`) nos servidores configurados. O
broker, e não o gateway, é o único componente com acesso ao Docker Engine.

### Decisão do owner — adiado em 2026-10-29, superada em 2026-10-31

O teste foi adiado até que as atualizações do agente Percival estivessem
concluídas e a imagem nova estivesse efetivamente em execução. Essa condição foi
atingida em 2026-10-31 e o teste foi executado; a pinagem do AgentMail e o teste
funcional estão registrados no tracker (§8.9, §8.10) e em E27. A instrução
original de não abrir a página até lá está superada.

### O que fazer se o teste for retomado

1. Abra a página WebUI da mesma instalação Percival que será consultada e entre
   normalmente. Use **Contêineres MCP** na barra lateral, ou **Configurações → Apps**.
   Se estiver usando a instalação Compose local padrão, abra
   `http://127.0.0.1:18790/#/mcp-containers`.
2. A página carrega a lista automaticamente usando a sessão autenticada do WebUI;
   não é preciso configurar uma integração MCP nem informar senha/token ao agente.
   A leitura exige o token normal do WebUI; elevação com senha do operador é para
   mutações e não deve ser solicitada para esta consulta.
3. Antes de abrir a página, identifique qual instalação/runtime é o alvo. Ao carregar,
   o `list()` chama `recover_pending()` antes de observar o estado; pode reconciliar
   uma transição interrompida, atualizar journal/audit ou enviar `recover`/`exclude`
   ao broker. Essa possibilidade está coberta pela autorização registrada acima.
4. Revise o inventário mostrado, incluindo estado salvo versus observado, conectividade,
   tools observadas e qualquer recovery. Se o objetivo for o agente registrar ou analisar
   o resultado, compartilhe apenas a saída/informação sanitizada; não compartilhe token.
   Containers históricos sem ownership comprovado permanecem recusados/não adotados.

**Aceite para a pendência:** resposta de `list()` pela interface autenticada, revisão
observada, distinção entre estado salvo/observado/conectividade e registro de todo
recovery, sem expor segredos. Não substituir o manager por edição manual de
`config.json`, journal, audit ou registry.

### Pendências residuais

- **Anomalia de audit** — dois eventos `committed` para um `started` — permanece
  registrada e **sem correção no código**. Não é item de aceite de issue aberta;
  está na lista de lacunas do plano de remediação.
- **Teto de memória sem efeito no runtime** — os contêineres em execução estão
  sem limite (`HostConfig.Memory = 0`); o §8.12 do tracker só passa a valer em
  um `restart`/`update-image` explícito, que recria o container. A decisão sobre
  recriar a frota está em D-1.

## 3. Revisão e versionamento dos contratos

**Estado: executado.** C01 e C03 foram aprovados em conteúdo por Bill em
2026-10-29 e registrados no commit da IaC
`bf9c25201453f1f9c89b9a49030def4b2a053599`; C02 está em ADR aprovado. Verificado
em 2026-11-30 na IaC (HEAD `0cf089b`): `docs/agent-runtime-contract.md` e
`docs/mcp-app-contract.md` declaram "base content approved by Bill on
2026-10-29", revision `0.2-approved`.

**Decisões já tomadas — não reabrir.** As decisões que valem para estes contratos
estão registradas em §8.3 do tracker (itens 8, 10, 12, 19 e 26) e em §8.5
(R-10). Em resumo, sem reabrir: R-02 foi supersedida por R-10 (default do broker
é acesso host amplo, com as exclusões de superfície de controle/estado/credencial);
schema externo `server.json` com extensão operacional versionada
`pblabs.app.yaml`; `pblabs-mcp-index` como destino dos manifests; Docker MCP
Catalog fora; cancelamento e deadline declarados por transporte, método e
deadline, sem obrigação geral de implementar cancelamento. Não reabra essas
escolhas — reabra apenas **evidência de implementação**, que tem gate próprio.

**Ação do owner**

1. **Concluído em 2026-10-29:** Bill aprovou o conteúdo de C01 e C03, incluindo os
   requisitos de runtime, lifecycle, metadata e as decisões R-06/R-09/R-10 acima.
   Não é necessário repetir a revisão de conteúdo.
2. **Concluído localmente:** os textos aprovados estão registrados no commit IaC
   `bf9c25201453f1f9c89b9a49030def4b2a053599`. **Pendente:** vincular esse SHA
   imutável aos consumidores e registrar as evidências correspondentes. Preserve
   o conteúdo aprovado; mudanças posteriores exigem nova revisão.
3. A aprovação dos documentos não equivale à implementação/validação dos schemas,
   à adoção por um deployment ou à autorização para publicar, implantar ou mutar
   runtime.
4. **Corrigido em 2026-11-30.** A instrução original ("`~/Projects/pblabs-mcp-index`
   não existe localmente"; "não criar repo remoto sem autorização própria") está
   **superada**: o path e o owner foram definidos por Bill e registrados no tracker
   (§8.3 item 14). O índice existe em `/home/bill/Projects/pblabs-mcp-index`, tem
   remote `bill-kopp-ai-dev/pblabs-mcp-index` (HEAD `df0828f`) e está publicado,
   com 6 manifests e `catalog.yaml` com `entries: []`. O `AgentMail` segue em
   `review.status: draft` — ver W-24 e D-7.
5. **Concluído:** C02 está em `docs/decisions/` da IaC, no ADR
   `2026-10-29-iac-c02-percival-executor-transport.md`, revision `0.2-approved`.
   O workspace IaC não tem repositório GitHub até a migração posterior dos
   projetos pessoais; a aprovação C02 não adota C01/C03 em deployments.

**Aceite para a pendência:** C02 está aprovado; após obter commit SHA, vinculá-lo ao
Percival e ao consumidor. Executar testes de capabilities no candidato limpo e CI
autenticado. A aprovação não substitui essa evidência nem os gates de implementação.

## 4. A-011 — preflight implementado pelo owner da IaC

O contrato que o Percival precisa oferecer/testar é: no mesmo daemon Docker, uma
segunda instalação ou writer concorrente deve ser recusado **antes de qualquer
mutação**. Mudar o nome do projeto Compose não conta como isolamento. O Percival
fornece fixture/teste de consumidor; a IaC é dona do preflight do bundle/instalação.

### Estado verificado em 2026-11-30

- A IaC tem remote `bill-kopp-ai-dev/positronic-bean-IaC` (HEAD `0cf089b`) e
  **contém** `scripts/preflight.py`, `scripts/bundle.py`, `bootstrap/install.sh`,
  `tests/test_preflight.py` e `tests/test_bundle.py`. A afirmação de 2026-10-29
  de que a árvore "não contém `scripts/`, `bootstrap/` ou `tests/`" era uma
  **inspeção pontual daquele dia**, não o estado atual.
- `python -m unittest discover -s tests -p 'test_preflight.py' -v` → **5 passed**
  (o registro de 2026-10-30 falava em 2).
- O **bundle P0-C existe**: `scripts/bundle.py` faz fetch, verificação de
  attestation e extração segura, com o ADR
  `2026-10-30-iac-a011-bundle-provenance.md`. O que continua não feito é a
  **instalação em host real** — é esse o sentido correto da frase "o bundle
  ainda não existe" que o tracker repetiu.
- A condição "produto testa o contrato que controla" está **pela metade**: nenhum
  teste do Percival consome `tests/mcp_docker/fixtures/a011/consumer.py`. Ver
  W-22 no plano de remediação.

### Critérios de validação do preflight

Quando executados, os artefatos devem ser rodados **somente em fixture
descartável ou ambiente isolado, nunca contra o daemon/runtime real**. A
validação deve demonstrar:

1. Uma instalação única no daemon de teste é aceita.
2. Uma segunda instalação no mesmo daemon é recusada antes de qualquer escrita,
   início, atualização ou remoção.
3. Um writer concorrente sobre o estado compartilhado também é recusado antes de
   mutar.
4. Alterar o nome do projeto Compose não contorna a recusa.
5. O estado da fixture antes e depois de cada tentativa recusada é idêntico.

Adicione também uma prova de corrida: iniciar duas tentativas em paralelo no daemon
descartável e demonstrar que exatamente uma adquire o direito de mutar, enquanto a
outra recusa antes da primeira mutação.

Depois da implementação, use o comando canônico que os repositórios documentarem
para rodar a fixture e os testes do preflight. Registre os SHAs de ambos os
repositórios, os comandos/resultados e a evidência de que as tentativas recusadas
não mutaram o estado.

**Aceite para A-011:** teste do contrato no Percival mais evidência da implementação
IaC nos SHAs correspondentes. A descrição do requisito neste guia, sem a implementação
e os resultados dos testes, não fecha o item.

### Registro histórico (2026-10-29/30)

Bill é o responsável pelos projetos e pela IaC; não há nomeação nem handoff
adicional a fazer. Na inspeção read-only de 2026-10-29 a árvore da IaC não
tinha os artefatos acima, e o `AGENTS.md` da IaC os descrevia como estrutura
recomendada, não como implementação presente. Antes de implementar, fechar em uma
especificação curta dois detalhes técnicos que determinam o desenho correto:
(a) identidade do daemon Docker, para que nomes de projeto Compose distintos não
contornem a detecção; (b) coordenação atômica e durável entre processos
concorrentes, de modo que uma recusa ocorra antes de qualquer escrita/ação no
daemon. O preflight deve falhar fechado se não puder estabelecer essas
propriedades. Esta restrição de instalação única vale para o aceite A-011 desta
campanha; não altera por si só a arquitetura geral, que prevê segregação de
instalações onde suportada.

Em 2026-10-30 a IaC criou `bootstrap/install.sh` como entrypoint canônico e o
integrou ao `scripts/preflight.py`. O teste IaC com Docker fake verifica
encaminhamento de argumentos, retenção/limpeza do writer lock e recusa da segunda
identidade antes da execução do bundle; a fixture consumidora Percival já cobre a
interface. `bash -n bootstrap/install.sh`: passou.

## 5. O que não é necessário fazer agora

A política de escopo da campanha é a do tracker Stage-2 (§1, §8.1 e as pendências
de §8.3). O recorte abaixo é o que se aplica às ações do owner.

- Não publicar imagem, wheel, pacote ou código-fonte.
- Não fazer deploy, cutover, piloto ou mudança de pins no runtime.
- Não executar o teste manual do manager: ele foi retomado (§2).
- Não fornecer Docker Hub push token nem segredo do manager ao agente por chat.
- Não restaurar trackers legados obsoletos.
- Não redecidir schema, destino de metadata ou formato de cancelamento/deadline já
  aprovados. O default de mounts foi atualizado por R-10; perfis por app continuam
  sujeitos à configuração e prova explícitas.
- Não corrigir as afirmações desatualizadas do tracker e do guia por conta
  própria: quem faz isso é o item W-25/W-26 do plano de remediação, para que o
  registro e a evidência fiquem em um só lugar.

Publicação, piloto e qualquer operação em runtime ativo continuam exigindo as
autorizações próprias já previstas no plano stage-2.

## 6. O que resta com você

| # | Ação | Onde está o detalhe |
|---|---|---|
| 1 | **Restaurar a agenda de CI** e registrar a causa | §1.4 deste guia (W-11) |
| 2 | **Decidir D-1…D-8** | §6 do plano de remediação; o registro definitivo vai para §8.3 do tracker |
| 3 | **Autorizar ou não o push** dos 4 commits locais | D-5; gate de CI para o §8.12 depende disso |
| 4 | **Vincular o SHA dos contratos** (`bf9c252…`) aos consumidores | §3 item 2 |

Quando concluir as ações que dependem de você, basta retornar com:

```text
CI: agenda restaurada e causa registrada em <ref do tracker>; ou causa escalada para D-8
Decisões: D-NEARING=<id> decisão=<texto>, artefatos=<lista explícita>
Manager: pendente residual=<anomalia de audit | teto de memória | nenhum>
Contratos: SHA bf9c252… vinculado aos consumidores=<lista>
```

Não inclua tokens, credenciais ou valores de configuração secretos nesse retorno.
