# Percival 10 — Implementação da instalação na máquina do usuário

**Data** 2026-12-11 · **Estado** aberto, Fase 0 e Fase 1 concluídas, Fases 2 a 5 por iniciar

**Revisão técnica** 2026-12-11, a partir dos checkouts locais registrados abaixo

**Revisão de identidade e credenciais** 2026-12-11, após verificar as chaves
SSH, as contas GitHub e as permissões de push: os remotes do produto e da IaC
passaram a usar a conta dona `p-bean-labs`. As lacunas de credencial viraram
tarefas do operador em
[Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4),
com o detalhe de execução na
[Fase 5](#fase-5--promover-os-artefatos-e-habilitar-a-página) e o registro no
[Registro de execução](#registro-de-execução).

**Fase 0** executada em 2026-12-11. Esta revisão incorpora os achados, as
restrições do ambiente e as decisões ainda abertas observadas nessa execução;
o registro está no [Registro de execução](#registro-de-execução).

**Decisões das restrições** 2026-12-11: Bill decidiu as portas do core, a
faixa de Python do bootstrap, a recriação do `.venv`, o uso de ShellCheck em
container e as duas credenciais; as tarefas de credencial ficaram entre as
Fases 1 e 4 e o registro está no
[Registro de execução](#registro-de-execução).

**Fase 1** iniciada em 2026-12-11: a candidata `linux/amd64` do gateway foi
construída numa worktree exclusiva e limpa no SHA `97396ded`, com
`percival-gateway:0.2.0-97396de` e image ID `sha256:04c5eadf…`. O artefato
transportável foi preservado com SHA-256 de arquivo próprio, e a carga e o
pull por digest no Engine descartável confirmam o digest da configuração
`sha256:f2a8fcc674ad…` como identidade estável. O job Docker da CI foi
reproduzido localmente, com manifesto de build, SBOM CycloneDX e os checks da
candidata, e o scan de release rodou com Trivy 0.77.0 sobre o tar preservado,
com a triagem registrada. Os registros estão em
[Registro de execução](#fase-1--candidata-construída--2026-12-11),
[Fase 1 — Artefato transportável e identidades](#fase-1--artefato-transportável-e-identidades--2026-12-11),
[Fase 1 — Job Docker da CI, manifesto de build e checks da candidata](#fase-1--job-docker-da-ci-manifesto-de-build-e-checks-da-candidata--2026-12-11),
[Fase 1 — Scan de release e triagem](#fase-1--scan-de-release-e-triagem--2026-12-11) e
[Fase 1 — Ensaio de instalação no Engine descartável](#fase-1--ensaio-de-instalação-no-engine-descartável--2026-12-11).

**Fase 1 — candidata de lançamento reconstruída em 2026-12-11.** A candidata
`0.2.0-97396de` foi superada pela correção do defeito de porta inválida. A
candidata de lançamento é `percival-gateway:0.2.1-fc0fa46`, no SHA
`fc0fa461`, com a cadeia de evidência da Fase 1 refeita: manifestos de
build, SBOM CycloneDX, scan de release com triagem, ensaio de instalação e
ensaio da WebUI. Registros em
[Candidata 0.2.1 reconstruída](#fase-1--candidata-021-reconstruída-e-manifestos-de-build--2026-12-11),
[Ensaios de instalação e da WebUI](#fase-1--ensaios-de-instalação-e-da-webui-na-candidata-021--2026-12-11) e
[SBOM e scan de release](#fase-1--sbom-e-scan-de-release-da-candidata-021--2026-12-11) e
[prova do novo bind](#fase-1--prova-do-novo-bind-do-gateway-na-candidata-021--2026-12-11).

**Dono** Bill Kopp · **Fases** P0-A a P0-C, com recuperação do core em P0-H

**Escopo** produto, instalador e integração de release do core Docker

O usuário baixa um script vinculado à versão, confere seu SHA-256 e o executa no
terminal. O instalador valida o bundle, usa o Docker local, prepara
`~/.percival` e orienta a abertura da WebUI em `http://127.0.0.1:8765`. A
imagem do gateway e do CLI é a mesma nos três hosts. A primeira release inclui scripts para
Linux x86-64, macOS Apple Silicon e Windows x64. Linux prova o fluxo completo.
Publicar também as duas entradas de desktop com os testes que forem possíveis
e com as lacunas de Docker Desktop documentadas, conforme a decisão de Bill
registrada em 11/12 no [Plano 02 da IaC](../../../positronic-bean-IaC/docs/plans/02-percival-instalacao-maquina-usuario.md#ordem-de-entrega).

O [Plano 02](../../../positronic-bean-IaC/docs/plans/02-percival-instalacao-maquina-usuario.md)
rege o rollout entre repositórios e registra as fichas de publicação. Este
plano detalha os lotes, interfaces e provas de execução. O
[Plano 09](09-2026-12-06-percival-package-and-state.md#gate-de-imagem-da-020)
define o pacote e o estado. O
[contrato de runtime](../agent-runtime-contract.md) rege os serviços. A
[governança do produto](../percival-governance.md#b13-release-authority)
rege a aprovação da candidata exata.

| Workspace | Entrega |
|---|---|
| `nanobot` | Imagem, contrato, smoke do gateway/CLI, evidência por SHA e rotina de promoção Docker Hub. |
| `positronic-bean-IaC` | Entradas Bash/PowerShell, bootstrap compartilhado, bundle, Compose de distribuição, instalação e recuperação. |
| `pblabs-landing-pages` | Comandos versionados e limites de validação no diálogo e na FAQ de `/ptbr`, quando autorizada a troca do aviso. |

Fases próprias cobrem broker/MCP, VPS, migração de `~/.nanobot` e
distribuição PyPI ou TUI. O Docker Engine ou Docker Desktop é um pré-requisito
instalado pelo usuário. O README e o guia distinguem a instalação pelo
checkout da distribuição Docker.

## Estado observado e trabalho necessário

| Workspace | Base local da revisão |
|---|---|
| Produto | `97396ded9b6623379227cb3895c5217d689bee9e` (base da candidata da Fase 1) mais este commit, dezesseis commits à frente de `origin/main` (`9fe3ceb6…`) e sem push. Remote `origin` em `git@github.com-pblabs:p-bean-labs/percival.git`. |
| IaC | `513ab76a10f37470d2553c35f58de44fe9b677a1`, árvore limpa, três commits à frente de `origin/main` (`10f60d1…`) e sem push. Remote `origin` em `git@github.com-pblabs:p-bean-labs/positronic-bean-IaC.git`. O código de `bootstrap/`, `scripts/`, `compose/` e `tests/` continua o de `6b1b484cc44b2f54dd88b8f97975e41930f3c081`; `513ab76` traz o tema do Obsidian commitado por pedido de Bill. |
| Site | `5627f12ae03cf637ac4d012da238498763fea223`, árvore limpa. Remote `origin` em `git@github.com:bill-kopp-ai-dev/pblabs-landing-pages.git`, na conta pessoal; a chave da conta dona não tem acesso a esse repositório. |

| Área | O que o código entrega hoje | Lacuna para este plano |
|---|---|---|
| Imagem e Compose | `percival-ai` 0.2.0, módulo e CLI `nanobot`. O `Dockerfile` constrói gateway, WebUI e CLI numa imagem, com `status` como comando padrão. Os labels OCI apontam para `p-bean-labs/percival`, e a Fase 0 construiu a candidata local `percival-gateway:0.2.0-209f306` (`sha256:6351ebd2…`, `linux/amd64`) em worktree limpa. O Compose do checkout constrói localmente, monta `~/.percival` com `create_host_path: false`, usa UID/GID configurável e inclui o perfil opcional `api`. O overlay IaC D-6 acrescenta limites de memória e depende de uma composição base. [Pacote](../../pyproject.toml) · [Caminhos](../../nanobot/product.py) · [Imagem](../../Dockerfile) · [Compose](../../docker-compose.yml) · [Overlay D-6](../../../positronic-bean-IaC/compose/percival.deploy.yml) | Produzir o Compose de distribuição com dois serviços e imagem por digest. Qualificar o novo bind nos bytes candidatos. |
| Saúde e senha | O endpoint da porta `18790` pode devolver 200 com WebSocket desativado ou antes de existir senha. `auth status` termina com 0 nos dois resultados e verifica apenas se `auth/verifier.json` existe. A camada de credenciais já oferece `is_usable()` para verificar a estrutura do arquivo. [Saúde](../../nanobot/cli/gateway_runtime.py) · [CLI de auth](../../nanobot/cli/auth.py) · [Credencial](../../nanobot/access/credential.py) | Disponibilizar ao instalador um resultado estável sobre a credencial e exigir WebSocket ativo no aceite do core. Provar login em ensaio próprio. |
| CI do produto | O job `docker` constrói gateway e broker `linux/amd64`, executa verificações da imagem e guarda manifestos locais, SBOM e resultados. O smoke I2 exige gateway e broker e usa um Engine descartável com overlays de fixture. [CI](../../.github/workflows/ci.yml) · [Smoke I2](../../scripts/percival-i2-runtime-smoke.py) | Guardar o artefato promovível e testar a composição de distribuição pelo instalador. O checkout não tem workflow de promoção Docker Hub para o core; por decisão de Bill em 11/12 a rotina vive em `p-bean-labs/positronic-apps`, que está vazio, e publica em `docker.io/pbeanlabs/percival`. |
| Bundle e preflight | `bootstrap/install.sh` exige checkout, invoca `bundle.py` (schema 1, entrada Bash) e delega a `preflight.py`. O preflight lê o Engine do ambiente, valida ou cria o claim antes do writer e remove o writer pelo nome. Fixtures usam dublês de Docker e `gh`. [Bootstrap](../../../positronic-bean-IaC/bootstrap/install.sh) · [Verificador](../../../positronic-bean-IaC/scripts/bundle.py) · [Preflight](../../../positronic-bean-IaC/scripts/preflight.py) · [Fixtures](../../../positronic-bean-IaC/tests/test_preflight.py) | Criar os dois assets autônomos e o empacotador, estender o verificador e adaptar o preflight compartilhado a um Engine fixado e à exclusão comprovada. Definir o registro e a recuperação do core na IaC. O repositório do bundle está definido, é SHA-256 e o workflow atestador ainda não existe. |
| Ambiente de ensaio | `scripts/percival-disposable-env.sh` cria HOME descartável e Engine `docker:27.5.1-dind` fixado por digest, com socket Unix no host e o HOME montado no mesmo caminho dentro do container; `up`, `status` e `down` falam sempre com o daemon externo. [Fixture](../../scripts/percival-disposable-env.sh) | Usar o fixture em todo ensaio com mutação, com verificação fail-fast antes da primeira escrita. Por decisão de Bill em 11/12, o Percival vivo desta máquina é removido antes dos ensaios que usam as portas do core, o bootstrap aceita a faixa do produto (`>= 3.11`), o ShellCheck roda em container fixado e o `.venv` do checkout é recriado. |
| Página | `/ptbr` usa `Download.astro` com aviso e contagem regressiva para 15/01/2027. O schema de conteúdo modela a seção de pré-lançamento. [Seção](../../../pblabs-landing-pages/percival/src/components/sections/Download.astro) · [Schema](../../../pblabs-landing-pages/percival/src/lib/content-schema.ts) · [FAQ](../../../pblabs-landing-pages/percival/src/data/percival/faq.ts) | Acrescentar os dados por alvo, a interação de seleção e cópia e os testes de `/ptbr` na etapa autorizada. |

## Fase 0 — Fixar base e preparar os repositórios

- [x] Selecionar os SHAs completos do produto e da IaC e registrar a árvore
  limpa usada para gerar os artefatos. Registrar o SHA do site ao alterar
  `/ptbr`. O build recebe versão de `project.version` e revisão explícita.
  Os scripts do checkout instalam `nanobot-ai` do PyPI upstream por padrão.
  [Bash](../../scripts/install.sh) · [PowerShell](../../scripts/install.ps1)
- [x] Confirmar namespace e nome canônico da imagem, repositório que publica o
  bundle, workflow atestador e referência pública de origem/documentação dos
  labels OCI. A governança já registra `pbeanlabs` como namespace pretendido
  e o nome `percival-gateway` aparecia no [AGENTS.md do produto](../../AGENTS.md)
  antes desta decisão.
  O Plano 02 usa `percival` no exemplo de pull. Unificar o nome no registro de
  release, Compose, bundle e guia após confirmar o alvo e suas permissões.
  Os labels OCI foram resolvidos na Fase 0 e apontam para
  `p-bean-labs/percival`; a candidata construída usa os valores novos.
  Resolver os labels antes de congelar a candidata, pois alterá-los muda sua
  identidade. A migração de owner já aconteceu; antes da primeira publicação
  I3.4 resta a revisão B13 do histórico tornado público. Nome e ID do
  repositório do bundle, workflow, `refs/tags/v<versão>` e onde as
  credenciais protegidas publicam estão registrados em
  [releasing.md](../releasing.md#docker-image-and-installation-bundle-registry).
  A divulgação de histórico privado segue a governança. A escolha e a
  verificação dos destinos públicos pertencem a P0-A. Fixtures podem usar
  identidades próprias enquanto essa etapa estiver aberta.
  **Resolvido em 11/12.** Namespace, repositório do bundle e referência
  pública dos labels OCI estão confirmados e registrados em
  [releasing.md](../releasing.md#docker-image-and-installation-bundle-registry);
  o label `org.opencontainers.image.source` e o `documentation` apontam para
  `p-bean-labs/percival` e a candidata construída usa os valores novos. Por
  decisão de Bill em 11/12, o nome canônico do repositório da imagem do gateway
  é `docker.io/pbeanlabs/percival`, o broker permanece
  `docker.io/pbeanlabs/percival-mcp-broker`, e a rotina protegida de promoção
  e o workflow atestador vivem em `p-bean-labs/positronic-apps`, com o atestador
  em `.github/workflows/attest-bundle.yml`. O registro está em
  [Registro de execução](#registro-de-execução). Restam a verificação da
  permissão de push, com `docker login` do operador, agora em
  [Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4),
  e a criação dos dois workflows nas Fases 2 e 5.
- [x] Inventariar os ambientes disponíveis e registrar arquitetura e versões
  de Engine, Compose, shell e Python. Preparar fixtures, build local e
  documentação de recuperação enquanto os destinos públicos estiverem
  pendentes. Usar HOME e Engine descartáveis para os ensaios com mutação.

## Restrições e decisões abertas observadas na Fase 0

Estas restrições valem para as Fases 1 a 5 e foram medidas no host de ensaio em
2026-12-11. As de identidade e credencial foram revistas no mesmo dia, depois
da verificação das chaves SSH e das contas GitHub.

- [ ] **Ensaio com mutação só no ambiente descartável.** Em 11/12 esta máquina
  rodava um Percival vivo: `nanobot-nanobot-gateway-1` publicava
  `127.0.0.1:18790` e `127.0.0.1:8765`, com o broker e seis
  containers `positronic-mcp-*`, e o estado real está em
  `~/.percival` e `~/.nanobot`. Bill autorizou em 11/12 remover essa instância
  em execução para os ensaios: a remoção alcança os containers da instância,
  preserva o estado em `~/.percival` e `~/.nanobot` e é registrada no
  [Registro de execução](#registro-de-execução) quando ocorrer. Restaurar a
  instância depois da campanha é decisão separada do operador. Todo ensaio que
  escreve estado, claim, rede ou container usa
  [percival-disposable-env.sh](../../scripts/percival-disposable-env.sh), e o
  comando de ensaio confere `HOME`, `DOCKER_HOST` e a versão
  do Engine antes da primeira escrita, abortando se o ambiente descartável não
  estiver ativo. Um ensaio que caia no daemon ou no HOME reais é falha de
  procedimento, não resultado de teste. Em 11/12 a remoção autorizada ocorreu
  e está registrada no
  [Registro de execução](#fase-1--ativação-do-compose-e-webui-pelas-portas-canônicas--2026-12-11);
  o ensaio que a executou conferiu `HOME`, `DOCKER_HOST` e a versão do Engine
  antes da primeira escrita e manteve toda a mutação no ambiente descartável.
  Bill decidiu em 11/12 restaurar a instância **no fim da execução do plano**,
  não durante as Fases 2 e 3, que ainda precisam das portas canônicas.
- [x] **Portas do host ocupadas.** **Resolvido em 11/12.** O instalador não
  aceita portas de host alternativas: os ensaios usam as portas canônicas
  `127.0.0.1:18790` e `127.0.0.1:8765`, e Bill autorizou remover o Percival
  vivo desta máquina para liberá-las. A recusa por porta ocupada continua
  obrigatória e é exercitada antes da remoção, contra o Percival vivo e sem
  mutação, ou depois dela contra um listener descartável nas mesmas portas.
  Para a verificação de saúde no loopback do host, o fixture precisa expor o
  gateway interno em `127.0.0.1:18790` e `127.0.0.1:8765` do host: o
  `--publish` atual publica portas do container do Engine descartável e não
  alcança um gateway ligado ao loopback interno, então a Fase 2 escolhe o
  mecanismo sem alterar o Compose de distribuição. Em 11/12 a recusa foi
  exercitada antes da remoção, contra o Percival vivo e sem mutação, e o
  alcance pelo fixture ficou validado no
  [ensaio da WebUI](#fase-1--ativação-do-compose-e-webui-pelas-portas-canônicas--2026-12-11).
- [x] **Python do bootstrap.** **Resolvido em 11/12.** O bootstrap aceita a
  faixa do produto (`requires-python >= 3.11`, em
  [pyproject.toml](../../pyproject.toml)) e valida a versão selecionada; 3.12
  continua a referência testada em todos os alvos e 3.11 é ensaiado antes de
  declarar o piso, porque a versão mínima oferecida reflete os testes
  executados. O host de ensaio tem Python 3.14 e 3.11 e não tem `python3.12`
  no PATH, mas tem um 3.12.14 gerenciado pelo `uv` em
  `~/.local/share/uv/python/`, então o ensaio não altera o sistema.
- [x] **Ferramentas ausentes no host.** **Resolvido em 11/12.** Sem
  `shellcheck` e sem `pwsh` no host. O ShellCheck roda em container fixado por
  digest, sem alterar o host, e a cobertura real de cada alvo é registrada na
  ficha da tag. A matriz Windows continua dependente de runner.
- [x] **Ambiente Python do checkout.** **Resolvido em 11/12.** O `.venv` está
  quebrado (aponta para `/usr/local/bin/python3`, inexistente, e é root), o que
  faz `uv run --no-sync` falhar. Bill autorizou recriá-lo: o ambiente é
  recriado como o usuário do checkout, com `uv`, apontando para um
  interpretador existente, e volta a rodar `pytest`, `basedpyright` e `ruff`.
  O diretório é ignorado pelo git e não é estado do Percival. Até a recriação,
  o ruff isolado (`uv tool run --from ruff==0.16.10 ruff check .`) cobre só o
  lint.
- [ ] **Engine do host e Engine descartável.** O host usa Engine 29.10.1 e o
  fixture entrega 27.5.1, a versão do gate do broker. Registrar qual Engine
  prova cada etapa: build e imagem preservada no host, ensaio com mutação no
  descartável.
- [ ] **Credenciais de registry.** Não há credencial do Docker Hub na máquina de
  ensaio, e o Docker Hub autentica por token, não por SSH. O nome canônico do
  repositório da imagem foi decidido em 11/12 (`docker.io/pbeanlabs/percival`,
  com `percival-mcp-broker` para o broker); a permissão de push continua em
  P0-A, com `docker login` do próprio operador. Por decisão de Bill em 11/12,
  essa credencial virou tarefa do operador em
  [Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4),
  executada antes da Fase 5 e sem bloquear as Fases 2 a 4. Até lá, os ensaios
  de pull usam registry descartável com identidade de teste.
- [x] **Identidade GitHub de escrita.** A máquina tem duas identidades SSH.
  `~/.ssh/id_ed25519` (`SHA256:qA9jaUf…`) autentica como `bill-kopp-ai-dev`
  (id `266513903`), com push sem admin em `p-bean-labs/percival`,
  `p-bean-labs/positronic-bean-IaC` e `p-bean-labs/percival-osm` e apenas
  leitura em `p-bean-labs/positronic-apps`. `~/.ssh/id_ed25519_pblabs`
  (`SHA256:bpNzS973…`) autentica como `p-bean-labs` (id `281259585`, conta
  de usuário, não organização), dona dos quatro repositórios. O `~/.ssh/config`
  separa as duas: `Host github.com` usa a primeira e `Host github.com-pblabs`
  usa a segunda. Por decisão de Bill em 11/12, os remotes `origin` do produto
  e da IaC passaram a `git@github.com-pblabs:p-bean-labs/…`; o site continua
  em `bill-kopp-ai-dev/pblabs-landing-pages`, sem acesso pela chave da conta
  dona. A escrita git foi confirmada por `git push --dry-run` em `percival` e
  na IaC, sem envio e sem branch de prova no remoto.
- [ ] **Credenciais de API da conta dona.** O `gh` conhece apenas
  `bill-kopp-ai-dev` (`~/.config/gh/hosts.yml`, sem variável de ambiente com
  token) e o token não tem o escopo `workflow`; a API de permissões de Actions
  de `p-bean-labs/percival` responde 403 para essa conta. Segredos, ambiente
  protegido, permissões de Actions, criação de release e atestação exigem
  token da conta dona, que só o operador fornece. Por decisão de Bill em
  11/12, o token virou tarefa do operador em
  [Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4),
  com PAT de escopo mínimo usado só no momento da ação; o detalhe de execução
  está na [Fase 5](#fase-5--promover-os-artefatos-e-habilitar-a-página).
- [ ] **Repositório do bundle em SHA-256.** `p-bean-labs/positronic-apps`
  anuncia `object-format=sha256`, enquanto produto e IaC são SHA-1, e um push
  SHA-1 falha com `the receiving end does not support this repository's hash
  algorithm`. O conteúdo do bundle e do workflow atestador precisa ser
  iniciado com `git init --object-format=sha256`. Não é restrição de
  permissão.
- [ ] **Histórico tornado público.** `p-bean-labs/percival` está
  público com o histórico inteiro do repositório privado, e a descrição pública
  ainda é a do upstream. A revisão B13 do histórico e a atualização da descrição
  são pendências do operador antes da primeira publicação.
- [x] **Workflow de promoção.** Por decisão de Bill em 11/12, a rotina
  protegida de promoção da imagem e o workflow atestador do bundle vivem em
  `p-bean-labs/positronic-apps`, que existe e está vazio, com o atestador em
  `.github/workflows/attest-bundle.yml`. A decisão está registrada em
  [releasing.md](../releasing.md#docker-image-and-installation-bundle-registry).
  Criar os dois workflows é trabalho das Fases 2 e 5.

## Fase 1 — Qualificar a imagem no produto

- [x] Construir a candidata `linux/amd64` em checkout limpo e diretório de saída
  exclusivo, usando [Dockerfile](../../Dockerfile), `uv.lock`, locks de canais
  e WebUI do mesmo SHA. Passar `VERSION` de `pyproject.toml` e
  `GIT_SHA` completo. Reusar
  [percival-docker-build.py](../../scripts/percival-docker-build.py), que já
  recusa árvore suja e tag existente, fixa as bases por digest, valida os labels
  e devolve o registro com image ID, plataforma e hashes dos locks.
  **Executado em 11/12.** Worktree exclusiva `.worktrees/97396de` no SHA
  `97396ded`, com registro em `.worktrees/build-97396de.json` fora do
  checkout; candidata `percival-gateway:0.2.0-97396de`, image ID
  `sha256:04c5eadf…`, `linux/amd64`. Evidência no
  [Registro de execução](#fase-1--candidata-construída--2026-12-11).
- [x] Guardar o artefato transportável do build, os labels OCI, a
  plataforma e o image ID. Usar, por exemplo, `docker image save` e
  `docker image load` com SHA-256 do arquivo e conferência do image ID após
  carga. O teste integrado, o scan e a promoção devem apontar para essa
  imagem preservada. Registrar separadamente o SHA-256 do arquivo, o
  image ID da configuração local e o digest do manifesto publicado. Se o
  registry devolver um índice, identificar também o manifesto selecionado
  para `linux/amd64` e conferir a configuração que ele referencia.
  **Executado em 11/12.** Artefato em
  `.worktrees/artifact-97396de/percival-gateway-0.2.0-97396de.tar`
  (260387840 bytes), SHA-256 do arquivo
  `151ef6b40682dad5f73c0f0a9aae3b4861aa97a7786a0dd38d236f6fcd4ffaa2`.
  Carga e pull por digest no Engine descartável 27.5.1 devolvem o mesmo
  image ID `sha256:f2a8fcc674ad…`, igual ao digest da configuração. Evidência
  no [Registro de execução](#fase-1--artefato-transportável-e-identidades--2026-12-11).
  **Refeito em 11/12 para a candidata 0.2.1.** Artefato em
  `.worktrees/artifact-fc0fa46/percival-gateway-0.2.1-fc0fa46.tar`
  (260386816 bytes), SHA-256 do arquivo `08c27c23866a9a46…`; carga e pull por
  digest no Engine descartável 27.5.1 devolvem o image ID
  `sha256:5c7c6ecaf1eb…`, igual ao digest da configuração. Evidência nos
  [ensaios de instalação e da WebUI](#fase-1--ensaios-de-instalação-e-da-webui-na-candidata-021--2026-12-11).
- [x] Reusar o job Docker da CI e `write_docker_ci_manifest.py` para registrar
  o contexto de build, os locks, as bases fixadas, o SBOM
  CycloneDX e os resultados já gerados. O manifestador valida plataforma e
  revisão e lê o rótulo de versão. Conferir também a igualdade do rótulo
  e de `nanobot --version` com a versão escolhida em `pyproject.toml`.
  Vincular os checks aplicáveis ao SHA da candidata (`pytest`, Ruff,
  BasedPyright, WebUI e checks afetados de empacotamento). Para a release
  com KG, registrar o run verde de `kg-platform.yml` no SHA candidato.
  Evidência reaproveitada mantém SHA, identidade do artefato e justificativa
  de aplicabilidade.
  **Executado em 11/12.** O manifestador aceitou a execução (exit 0) com image ID
  `sha256:04c5eadf…`, `linux/amd64`, revisão `97396ded…`, versão `0.2.0`, quatro
  bases por digest e os três hashes de lock; o contexto de build foi auditado
  em 22,24 MB, com 0 canaries vazados de 19; o SBOM CycloneDX 1.6 tem 5125
  componentes; `pyproject.toml`, rótulo OCI e `nanobot --version` dão o mesmo
  `0.2.0`. Checks vinculados ao SHA da candidata: `pytest`, Ruff,
  BasedPyright, WebUI (2655 testes), TUI (275 testes) e empacotamento
  (`uv build` e `twine check`). O gate KG remoto verde `40955054971` em
  `0c303def` foi reaproveitado com justificativa de aplicabilidade — nenhum
  path do gate mudou até a candidata — e o gate também passou localmente no
  SHA da candidata. Evidência no
  [Registro de execução](#fase-1--job-docker-da-ci-manifesto-de-build-e-checks-da-candidata--2026-12-11).
  O manifesto de build foi refeito para a candidata 0.2.1 no SHA
  `fc0fa461`, com os dois manifestos gerados; o SBOM CycloneDX citado acima
  pertence à candidata superada e foi refeito para a 0.2.1, do gateway e do
  broker. Evidência no
  [Registro de execução](#fase-1--candidata-021-reconstruída-e-manifestos-de-build--2026-12-11)
  e no
  [SBOM e scan de release](#fase-1--sbom-e-scan-de-release-da-candidata-021--2026-12-11).
  [CI](../../.github/workflows/ci.yml) · [Manifesto de build](../../scripts/write_docker_ci_manifest.py) · [Gate KG](../../.github/workflows/kg-platform.yml) · [Checklist de release](../releasing.md#prepare-a-candidate)
- [x] Fazer o scan de release na imagem exata com versão do scanner, data
  da base e triagem conforme a política vigente. A decisão D-4 mantém a CI
  atual com SBOM.
  **Executado em 11/12.** Trivy 0.77.0 sobre o tar preservado, em modo
  `--offline-scan` e sem socket do Docker, com a base de vulnerabilidades
  `UpdatedAt 2026-12-11T19:05:46Z`: 644 registros de vulnerabilidade, 0
  segredos e 0 misconfigurations. A triagem separou 261 registros herdados da
  base fixada de 348 sem correspondência nela, comparou a versão instalada com
  a versão corrigida de cada achado e apontou 557 registros expostos.
  D-4 mantém a CI só com SBOM: o scan não reprova o build e não aprova VEX,
  release ou promoção. **Este scan cobre a candidata superada
  `0.2.0-97396de`**; o scan da candidata 0.2.1 (`fc0fa461…`) foi refeito sobre
  o tar preservado da candidata, com a mesma base de vulnerabilidades, e a
  exposição resultante saiu byte a byte igual à da candidata superada.
  Evidência no
  [Registro de execução](#fase-1--scan-de-release-e-triagem--2026-12-11) e no
  [SBOM e scan de release](#fase-1--sbom-e-scan-de-release-da-candidata-021--2026-12-11).
  [Stage-2, decisões do owner](closed/01-2026-10-27-stage-2-remediation-plan.md#83-decisões-registradas-e-ações-do-owner)
- [x] Extrair ou reusar no [smoke do produto](../../scripts/percival-i2-runtime-smoke.py)
  as provas do core. Carregar a candidata em Engine descartável e usar
  o Compose de instalação da Fase 2 no percurso integrado. Ensaiar o pull
  por digest em registry descartável com identidade de teste, reaproveitando
  o formato do Compose de release. Verificar o único bind de estado em
  `/home/nanobot/.percival`, UID/GID não root, raiz somente leitura,
  portas locais e ausência de socket Docker no gateway. Reusar as
  verificações I2 de processo, init, permissões e
  SIGTERM e os testes existentes da resposta 503 com o WebSocket requerido
  indisponível.
  **Executado em 11/12.** Ensaio novo do produto
  ([percival-install-smoke.py](../../scripts/percival-install-smoke.py)) que
  herda as provas de core do smoke I2 sem alterá-lo: a candidata preservada
  foi carregada num Engine 27.5.1 descartável, publicada num registry
  descartável com identidade de teste e puxada por digest
  (`sha256:2b9bceb6…`, config `sha256:f2a8fcc674ad…`).
  **Refeito em 11/12 para a candidata 0.2.1**, com o tar `08c27c23866a9a46…`,
  digest `sha256:cd1807958ab6b494…` e config `sha256:5c7c6ecaf1eb…`; ver os
  [ensaios de instalação e da WebUI](#fase-1--ensaios-de-instalação-e-da-webui-na-candidata-021--2026-12-11). O Compose de
  instalação da Fase 2, em cópia de ensaio, foi ativado: um bind de estado,
  usuário `1000:1000`, raiz somente leitura, portas em loopback e nenhum
  socket Docker no gateway; parada graciosa com saída 0. O `/health` respondeu
  503 `degraded` com o WebSocket requerido indisponível e voltou a 200
  depois. Evidência no
  [Registro de execução](#fase-1--ensaio-de-instalação-no-engine-descartável--2026-12-11).
  [Teste de saúde](../../tests/cli/test_commands.py)
- [x] Rodar a ativação do Compose entregue pela entrada Linux e verificar
  a WebUI pelas portas canônicas do host, liberadas pela remoção autorizada do
  Percival vivo e alcançadas pelo fixture segundo a
  [restrição de portas](#restrições-e-decisões-abertas-observadas-na-fase-0). Exercitar
  `/auth/login`, `/webui/bootstrap` e a conexão WebSocket autenticada,
  reutilizando o padrão de `test_gateway_webui_smoke.py`. Abrir uma sessão
  descartável pela interface e relê-la após restart, com novo login se
  necessário. Usar dados sintéticos e fixture de provedor quando o caminho
  testado precisar de resposta. Conferir se a página e seus assets são os
  empacotados na imagem e registrar prontidão do core independente da
  configuração de provedor.
  [Smoke WebUI](../../tests/webui/test_gateway_webui_smoke.py)
  **Executado em 11/12.** Ensaio novo do produto
  ([percival-webui-smoke.py](../../scripts/percival-webui-smoke.py)), com
  fixture sintético de provedor ao lado: a recusa por porta ocupada foi
  exercitada contra o Percival vivo e sem mutação, e só depois a remoção
  autorizada da instância, com o estado em `~/.percival` e `~/.nanobot`
  preservado. A WebUI foi verificada pelas portas canônicas do host,
  alcançadas pelo fixture: `/auth/login`, `/webui/bootstrap`, WebSocket
  autenticada, sessão descartável relida após restart com novo login, turno
  respondido por fixture sintético, página e assets idênticos aos
  empacotados na imagem e core pronto sem configuração de provedor.
  Evidência no
  [Registro de execução](#fase-1--ativação-do-compose-e-webui-pelas-portas-canônicas--2026-12-11).
- [x] Reconstruir a candidata depois da correção da porta inválida e refazer a
  cadeia de evidência da Fase 1. A candidata `0.2.0-97396de` foi superada pela
  correção do `ValueError` de porta inválida
  ([registro](#fase-1--correção-do-defeito-de-porta-inválida--2026-12-11)): novo
  build a partir do SHA atual, versão 0.2.1, novo SBOM, novo scan de release,
  novo ensaio de instalação e novo ensaio da WebUI. Só essa candidata pode ser
  submetida ao B13 e promovida na Fase 5.
  **Executado em 11/12.** A cadeia inteira foi refeita sobre a candidata
  `percival-gateway:0.2.1-fc0fa46`, no SHA `fc0fa461`: bump de versão para
  0.2.1 com os espelhos completos, build das duas imagens em worktree limpa,
  os dois manifestos de metadados, o SBOM CycloneDX do gateway e do broker, o
  scan de release com Trivy 0.77.0 e triagem sobre o tar preservado, o ensaio
  de instalação e o ensaio da WebUI no Engine descartável 27.5.1. A exposição
  do scan saiu byte a byte igual à da candidata superada, porque a base
  fixada e os locks não mudaram. Registros em
  [Candidata 0.2.1 reconstruída](#fase-1--candidata-021-reconstruída-e-manifestos-de-build--2026-12-11),
  [SBOM e scan de release](#fase-1--sbom-e-scan-de-release-da-candidata-021--2026-12-11) e
  [ensaios de instalação e da WebUI](#fase-1--ensaios-de-instalação-e-da-webui-na-candidata-021--2026-12-11).
  A promoção, a assinatura e a restauração da instância viva continuam
  fora deste item.
- [x] Registrar a prova do novo bind do gateway com a candidata escolhida
  e referenciá-la uma vez no gate do Plano 09. O subensaio do perfil
  com broker do Plano 09 segue junto ao
  [Plano 04 da IaC](../../../positronic-bean-IaC/docs/plans/04-percival-mcp-agentico.md).
  O bundle do core contém gateway e CLI.
  **Executado em 11/12.** A prova do novo bind do gateway foi feita com a
  candidata `percival-gateway:0.2.1-fc0fa46`, no SHA `fc0fa461`, sobre o tar
  preservado que o scan e os ensaios já cobriram, no Engine descartável
  27.5.1: os bytes da candidata resolvem o estado para
  `/home/nanobot/.percival`, o gateway em execução resolve o próprio config
  para `/home/nanobot/.percival/config.json`, o container tem um único mount —
  o bind de estado, sem socket do Docker —, e o estado criado pelo processo
  chega ao host por esse bind, sem árvore legada ao lado. Onze checks, todos
  aprovados. O gate do Plano 09 referencia a prova uma vez. O subensaio do
  perfil com broker não foi executado e segue no Plano 04 da IaC. Evidência no
  [Registro de execução](#fase-1--prova-do-novo-bind-do-gateway-na-candidata-021--2026-12-11).

## Preparação de credenciais do operador (entre as Fases 1 e 4)

Estas tarefas são de credencial: não publicam imagem, tag nem release. Bill
decidiu em 11/12 que as duas acontecem antes da Fase 5 e ficam registradas
aqui, entre as fases de implementação, para não se perderem. Nenhum segredo
entra em commit, log, plano ou conversa, e o detalhe de execução na promoção
continua na [Fase 5](#fase-5--promover-os-artefatos-e-habilitar-a-página).

- [ ] **Credencial do Docker Hub (operador, antes da Fase 5).** Bill executa
  `docker login` na máquina de ensaio com a conta `pbeanlabs`, sem expor o
  token em flag, log ou plano. Em seguida, verificar a permissão de push no
  namespace `pbeanlabs` com um push de prova sob tag descartável em
  `docker.io/pbeanlabs/percival`, removida depois; se Bill preferir não
  publicar nada antes do B13, registrar a verificação como pendente. Esta
  tarefa não bloqueia as Fases 2 a 4: até ela, os ensaios de pull usam
  registry descartável com identidade de teste.
- [ ] **Token de API da conta dona `p-bean-labs` (operador).** Bill fornece um
  PAT de escopo mínimo, com `repo` e `workflow`, usado apenas no momento da
  ação; o `gh` continua autenticado como `bill-kopp-ai-dev` e nada é gravado
  em arquivo de plano ou commit. O token destrava a criação e a alteração de
  workflows, segredos, ambiente protegido, permissões de Actions, releases e
  atestação, que hoje respondem 403 para a conta pessoal; sem ele, essas ações
  ficam com o operador.

## Fase 2 — Implementar a instalação na IaC

### Entradas, bundle e operação comum

- [ ] Criar `bootstrap/install-percival.sh` para Linux/macOS e
  `bootstrap/install-percival.ps1` para Windows. Cada script leva uma cópia
  do mesmo bootstrap em Python na faixa do produto (`>= 3.11`, com 3.12 como
  referência testada), gerada na preparação dos assets
  com as rotinas existentes de
  [bundle.py](../../../positronic-bean-IaC/scripts/bundle.py) e
  [preflight.py](../../../positronic-bean-IaC/scripts/preflight.py).
  Materializar esse código em arquivo temporário privado antes do download
  do bundle e invocá-lo preservando stdin, stdout, stderr, argumentos e
  código de saída. Remover o temporário em sucesso e falha recuperável.
  Os assets rodam fora do checkout. As fixtures exercitam o fonte e os
  assets gerados. Usar o Bash do macOS no ensaio e PowerShell 7 x64 como
  referência inicial no Windows.
- [ ] Checar Docker, Compose v2, GitHub CLI e Python disponíveis, com
  orientação específica quando faltar um deles. A entrada Windows usa
  Python e Docker CLI do próprio Windows e preserva o terminal para
  `auth init`. Documentar a resolução de `python3` no Unix e
  `py -3.12` no Windows, validar a versão de Python selecionada e testar o
  guia em conta limpa. Por decisão de Bill em 11/12, o bootstrap aceita a
  faixa do produto e não exige exatamente 3.12: `py -3.12` continua a
  referência documentada no Windows e 3.11 só entra no piso depois de
  ensaiado. O exemplo do Plano 02 chama `powershell` no último
  passo. Se a matriz qualificar PowerShell 7, atualizar o exemplo para
  `pwsh` antes de copiá-lo para a página. A versão mínima oferecida reflete
  os testes executados.
- [ ] O [bundle v1](../../../positronic-bean-IaC/docs/deployment-bundle-v1.md)
  exige hoje entrypoint Shell validado com `bash -n`. Implementar suporte
  comum a payload Python por schema 2 com entrypoint fixado, por exemplo
  `install.py`, e preservar a leitura v1 e seus testes. Criar o empacotador
  da IaC e atualizar o contrato no mesmo lote. Definir os arquivos do
  payload no contrato v2. Incluir a entrada, o modelo Compose e os dados
  de versão, referência OCI, plataforma e revisão do produto em arquivos
  cobertos pelo manifesto. Derivar esses dados da ficha da candidata e
  conferir a igualdade entre o manifesto, o Compose renderizado e o que
  será exibido ao usuário. O schema seleciona a entrada e o interpretador
  permitidos. Fazer validação sintática do Python sem executar a entrada.
  Reusar o download HTTPS restrito aos assets esperados, os limites de
  tamanho, a lista exata de arquivos, os hashes e a extração de arquivos
  regulares. Acrescentar fixtures para colisões de caixa, nomes reservados
  e nomes alternativos no Windows, além de conteúdo ou identidade
  divergentes. O bundle é publicado em `p-bean-labs/positronic-apps`, e
  os metadados registram a revisão da IaC e a revisão do produto.
- [ ] Fazer download sem token e verificar a atestação conforme
  [A-011](../../../positronic-bean-IaC/docs/decisions/2026-10-30-iac-a011-bundle-provenance.md)
  antes de abrir o arquivo. O v1 chama `gh attestation verify` com
  `--repo`, `--signer-workflow` e `--source-ref`. Na preparação, verificar
  com `gh` em perfil limpo, sem token no ambiente ou credenciais salvas.
  Se a consulta pela API pedir login, entregar a atestação `.jsonl` como
  asset da tag para o percurso sem conta. Verificar com `--bundle` e
  `--custom-trusted-root`, exigir workflow e ref esperados e comparar o
  ID do repositório extraído do resultado criptograficamente verificado
  com o ID fixado no bootstrap. Os valores de confiança são
  `--repo p-bean-labs/positronic-apps` (id `1492901350`),
  `--signer-workflow p-bean-labs/positronic-apps/.github/workflows/attest-bundle.yml`
  e `--source-ref refs/tags/v<versão>`. Fixar também a raiz ou seu hash no
  script.
  Exercitar uma assinatura real e as recusas de arquivo alterado e de
  identidade incorreta.
  [Referência do `gh`](https://cli.github.com/manual/gh_attestation_verify) · [Verificação local da atestação](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/verify-attestations-offline)
- [ ] Implementar um modo de inspeção sem efeitos, um modo guiado em
  terminal e flags para automação Linux. Usar `--inspect`,
  `--non-interactive` e operações explícitas de atualização e recuperação,
  com parâmetros PowerShell equivalentes.
  `--inspect` pode usar temporários e consultar o Engine. Deve terminar
  sem executar o payload, puxar a imagem, criar claim ou alterar estado.
  A automação Linux precisa distinguir por resultado estável a inspeção,
  a preparação que ainda requer senha, a ativação, a recusa e a
  reconciliação. Fechar nomes e códigos de saída junto às fixtures e aos
  exemplos. Associar o diagnóstico à etapa e à ação de retomada.
  O guia manual usa os mesmos assets e operações protegidas. Reservar
  entradas de fixture para testes e preservar a verificação de seu
  bundle, mesmo usando arquivo local. Exibir etapa antes de download,
  pull e espera de saúde. Distinguir instalação preparada aguardando
  senha, saudável, recusada, recuperada e pendente de reconciliação.

### Compose, Engine e estado

- [ ] Entregar um Compose de distribuição derivado de
  [docker-compose.yml](../../docker-compose.yml) e do
  [overlay D-6](../../../positronic-bean-IaC/compose/percival.deploy.yml).
  Fixar gateway e CLI à mesma referência `tag@sha256:…` e
  `platform: linux/amd64`. Usar mount bind em formato longo com
  `create_host_path: false`, portas `127.0.0.1:18790` e
  `127.0.0.1:8765`, `init: true`, raiz somente leitura, tmpfs e
  `no-new-privileges`. Preservar o comando `gateway`,
  `PERCIVAL_DOCKER_GATEWAY_HOST=0.0.0.0` para a escuta interna e os 60 s
  de parada graciosa. O CLI fica em perfil explícito, com execução pontual e
  sem portas, healthcheck ou restart. Fixar usuário não root nos dois
  serviços, pois o caminho root de `entrypoint.sh` tenta aplicar `chown`
  recursivo no estado antes de reduzir privilégios. Aplicar no gateway
  `mem_limit: 2048m` e `memswap_limit: 2560m` e conferir os limites efetivos
  no Engine.
  Usar projeto, arquivo e ambiente explícitos. Validar
  `docker compose config --quiet` e a saída JSON antes de pull/up,
  reaproveitando as regras de
  [check_compose_contract.py](../../scripts/check_compose_contract.py) nos
  testes de integração. Na validação do instalador, exigir os dois serviços
  previstos e conferir digest, plataforma, usuário, portas, mounts,
  privilégios e ausência de `build:` e socket Docker. Depois do pull
  explícito, usar comandos que impeçam build ou pull implícito na ativação.
  Exercitar caminho com espaços, drive e barras no Windows e interferência
  de `.env`, `COMPOSE_*` e `DOCKER_DEFAULT_PLATFORM`.
  A política de Engine do core deve sustentar o acesso exclusivo pelo
  loopback. A Docker documenta alcance a partir do mesmo segmento de rede
  em versões anteriores à 28.0.0. Registrar a versão e o backend aceitos
  para o core e provar o limite de rede no ensaio Linux. O gate 27.x de
  compatibilidade do broker continua no Plano 04.
  [Entrypoint](../../entrypoint.sh) · [Publicação de portas no Docker](https://docs.docker.com/engine/network/port-publishing/)
- [ ] Resolver e fixar contexto, endpoint local e Engine ID desde a
  primeira leitura até a última operação, inclusive no payload e na
  recuperação. Passar a mesma seleção explícita ao Compose e ao preflight,
  inclusive para a inspeção e liberação do writer. Conferir a identidade
  antes da primeira mutação, na retomada e antes de aceitar prontidão ou
  remover recursos. Resolver o contexto com uma consulta e aceitar apenas
  transportes locais comprovados para o host, como socket Unix e named pipe
  do Windows. Recusar endpoint remoto, troca de Engine, conflitos com
  `DOCKER_HOST`/`DOCKER_CONTEXT` e backend Windows containers. Preservar
  o contexto global. No ensaio, o Engine descartável expõe um socket Unix no
  host e monta o HOME de ensaio no mesmo caminho dentro do container, para que
  o bind resolvido pelo Engine interno seja o mesmo diretório que o host
  enxerga. O mesmo fixture precisa expor o gateway interno nas portas
  canônicas do loopback do host, para que a verificação de saúde seja feita no
  host sem alterar o Compose de distribuição; o mecanismo é escolhido nesta
  fase.
- [ ] Testar os quatro avisos do Plano 02 (CLI ausente, daemon inacessível,
  containers que não são Linux e Compose v2 ausente) em pt-BR, inglês e
  espanhol, incluindo a precedência de `LC_ALL`, `LC_MESSAGES`, `LANG`,
  `$PSUICulture` no Windows e os fallbacks previstos. Conferir ausência de
  pull, claim e escrita em cada recusa.
- [ ] Para Apple Silicon, enviar a plataforma OCI explicitamente e
  validar uma execução curta do CLI da imagem, sem bind
  de estado, antes de inicializar dados. Erro de emulação ou de
  compartilhamento orienta o usuário a revisar o Docker Desktop.
- [ ] Corrigir o preflight compartilhado que usa a reserva
  `pblabs-installation-claim-v1` e o writer
  `pblabs-installation-writer-v1` do
  [preflight](../../../positronic-bean-IaC/docs/preflight.md). Serializar
  criação e validação do claim e alterações de estado sob exclusão.
  Usar o ID retornado na criação e validar nome e labels, incluindo
  Engine e instalação, antes do payload. Tratar falha de consulta
  separadamente de ausência e recusar mais de um ID para o mesmo nome.
  A criação de rede por nome, mesmo seguida de inspeção, carece de uma
  garantia de exclusão para essa sequência. Validar um mecanismo de
  aquisição atômica no Engine e ajustar o contrato compartilhado antes
  de liberar o percurso caso a rede sozinha não ofereça essa garantia.
  Manter o bootstrap v1 e os demais consumidores sob a mesma exclusão.
  [Comportamento de nomes de redes no Docker Engine](https://docs.docker.com/reference/cli/docker/network/create/)
- [ ] Exercitar duas invocações sincronizadas em Engine descartável, com o
  mesmo ID e com IDs distintos. Exigir que apenas uma alcance o trecho
  protegido. Testar erro de inspeção e interrupção, inclusive com filho
  ativo, e liberar apenas o ID próprio depois que o escritor encerrar.
  Preservar claim e identidade após interrupção. Atualizar o runbook com
  as provas necessárias para intervenção sobre um writer residual.
- [ ] Fixar o local e o formato do registro privado da instalação na IaC.
  Associar o ID estável ao Engine, projeto e caminho absoluto de estado.
  Persistir a identidade inicial de forma retomável antes de reservar
  permanentemente o daemon. Conferir claim, portas, labels e mounts
  existentes e detectar outro escritor, inclusive instalação via checkout.
  Se já houver estado sem vínculo comprovado, preservar os dados e
  indicar reconciliação. Na instalação nova, criar `~/.percival` sob
  exclusão e provar leitura e escrita por meio do mesmo bind e usuário
  efetivo da composição. No Linux usar o UID/GID da conta e verificar
  permissões. No Docker Desktop testar o bind real, com o caminho nativo
  da conta, e as proteções efetivas do sistema de arquivos. Manter
  `~/.nanobot` fora do fluxo de instalação.
- [ ] Com os escritores parados, executar `onboard` somente quando faltar
  `config.json` em estado novo ou reconhecido como inicialização incompleta.
  Em configuração existente, a CLI pode oferecer sobrescrita e `--refresh`
  grava o arquivo. Usar a validação do produto para recusar configuração
  inválida e orientar reconciliação, sem chamar o onboard de rotina na
  reexecução. Provar que a preparação cria o workspace no bind esperado e
  que repetir a mesma versão preserva a configuração e o verificador. A
  CLI grava `config.json` antes de sincronizar os templates do workspace.
  Ensaiar a interrupção nesse intervalo e definir uma retomada que conclua
  o workspace incompleto dentro do mesmo estado reconhecido e preserve a
  configuração já gravada.
  [Onboard](../../nanobot/cli/commands.py) · [Configuração](../../nanobot/config/loader.py)
- [ ] Acrescentar uma saída estável para automação, por exemplo
  `nanobot auth status --json`, com os resultados ausente, utilizável e
  inutilizável. Reusar `AccessCredential.is_usable()` e manter o texto e
  a saída padrão da CLI para seus consumidores atuais. Testar os três
  estados pelo CLI da imagem, incluindo arquivo corrompido e recusa de
  sobrescrita.
  [CLI de auth](../../nanobot/cli/auth.py) · [Teste de verificador corrompido](../../tests/access/test_credential.py)
- [ ] Chamar `docker compose run --rm nanobot-cli auth init`
  apenas com ausência confirmada e TTY de ponta a ponta. Exercitar o prompt
  sem eco com entrada sintética e preservar o terminal do usuário em Bash
  e PowerShell. Senhas ficam fora de flags, subprocessos com captura e logs.
  Rodar novamente a inspeção após o init. Com senha ainda ausente e sem
  terminal, devolver a preparação com o comando de retomada pelo instalador
  protegido. Com verificador inutilizável, orientar reconciliação sem
  substituição automática. Iniciar o gateway somente com verificador utilizável.
- [ ] Correlacionar projeto, container, image ID/digest, mount e bind
  de porta no Engine escolhido. Consultar `GET /health` diretamente no
  loopback do host, sem proxy, com tempo limite e novas tentativas durante
  o startup. Exigir 200, `ready: true`, `websocket: "running"` e resposta
  da WebUI na porta `8765`. Provar recusa de 503, 200 com WebSocket
  desativado e 200 de um serviço alheio. Ao repetir o mesmo digest, um
  gateway saudável com a identidade esperada segue ativo e o instalador
  devolve a URL. A verificação de login pertence ao ensaio da Fase 1.
- [ ] Definir e versionar a estrutura de `deployment.lock` na IaC e
  gravá-lo por substituição atômica após a prontidão esperada, sob a mesma
  exclusão. Registrar versão, SHA do produto, referência OCI, digest do
  manifesto, image ID, plataforma OCI, SO do host, Engine ID, ID de
  instalação, projeto e caminho de estado. Manter o último registro
  saudável até concluir uma nova ativação. Guardar separadamente, em
  arquivo privado e com atualização atômica, as informações mínimas para
  reconciliar uma tentativa em andamento. Conservar a referência e o
  Compose anterior validado fora da área temporária do bootstrap. Testar
  escrita interrompida no registro e permissão de escrita negada. Logs
  operacionais ficam em local privado e omitem credenciais, conteúdo de
  configuração e sessões. `capabilities.lock` pertence ao MCP Manager.

## Fase 3 — Ensaiar reexecução, falha e recuperação

- [ ] Usar duas candidatas identificadas no Linux. Instalar A em estado
  descartável, abrir a WebUI, autenticar, gravar dados de teste, reiniciar e
  repetir A. Usar registro e verificador existentes na reexecução.
- [ ] Validar e adquirir B antes de interromper A. Registrar a intenção de
  troca sob exclusão, conservar o Compose e o digest anteriores e
  reconciliar trabalho ativo antes de parar os escritores do estado.
  Classificar a compatibilidade. Quando B puder alterar dados de forma
  incompatível, criar backup consistente antes de iniciar B, com os
  escritores parados. Incluir configuração, verificador, sessões e workspace
  e os dados persistentes que o ensaio usar. Conferir integridade e
  permissões do backup e documentar a restauração com o digest anterior.
- [ ] Ativar B e verificar dados, porta e identidade após a troca. O
  ensaio entre tags públicas fica para a segunda versão publicada.
- [ ] Injetar falha de pull, porta ocupada (com listener descartável nas
  portas canônicas, já que o Percival vivo foi autorizado a ser removido),
  health incorreto, concorrência e interrupções após preparar o estado e após
  subir B antes de gravar o lock. Em cada caso, conferir o último lock saudável
  e se houve alteração de dados. Na retomada comparar claim, writer, projeto,
  Compose, imagem, mounts, container e registro de tentativa. Com B saudável e
  identidade confirmada, testar a conclusão do registro.
- [ ] Em caso de falha de B, restaurar
  A com o estado compatível ou restaurar A e o backup juntos. Conferir
  após a recuperação o digest, a saúde, o login e a mesma sessão
  descartável. Se a recuperação falhar ou a identidade for ambígua,
  preservar os artefatos e indicar a intervenção exigida pelo runbook.
- [ ] Testar a operação de parar ou retirar somente os recursos do core no
  projeto identificado, incluindo recusa diante de labels divergentes.
  Preservar `~/.percival`, a referência de recuperação e o claim por
  padrão. A liberação do claim segue o runbook do preflight. Procedimento
  manual e operação automatizada usam as mesmas verificações de identidade.
  Exercitar falhas pelo instalador, além das fixtures do produto e da IaC.

## Fase 4 — Matriz e critérios de liberação

| Ambiente | O que executar | Evidência |
|---|---|---|
| Linux x86-64 com Engine descartável | `bash -n`, ShellCheck em container fixado por digest, verificação real do bundle, Compose renderizado, concorrência do preflight, instalação guiada e por flags, retomada para a senha, login, restart, reexecução e recuperação. Verificar usuário efetivo, limites e portas no Engine e acesso à WebUI pelo host, com [percival-disposable-env.sh](../../scripts/percival-disposable-env.sh) e as portas canônicas do host, liberadas pela remoção autorizada do Percival vivo em 11/12. | Instalação do core de ponta a ponta. Na promoção, repetir o percurso guiado em conta limpa adquirindo script, bundle e imagem públicos. |
| Runner macOS arm64 | Bash do runner, `shasum -a 256`, Python e `gh`, propagação de argumentos e código de saída, caminhos com espaços, locale e chamadas Docker por fixture. Exercitar falhas de compartilhamento e de execução da plataforma simuladas. Validar os bytes dos assets candidatos. | Script e comportamento do adaptador de host exercitados no runner. |
| Runner Windows x64 | Parser e execução no PowerShell, `Get-FileHash`, Python e `gh` nativos, perfil com espaços, drives, `\` nos caminhos, código de saída e mensagens com Docker simulado. Validar os bytes dos assets candidatos e a detecção de restrições de política sem alterá-las. | Script e comportamento do adaptador de host exercitados no runner. |
| Mac Apple Silicon / Windows 11 x64 com Docker Desktop local disponível | Usar os scripts e hashes publicados em conta de usuário. Registrar arquitetura, versão e backend. No Mac, observar execução `linux/amd64` em emulação. No Windows, observar containers Linux e o backend escolhido. Exercitar download com as políticas padrão, bind real, login na WebUI, restart, reexecução e recuperação. | Homologação complementar por host e backend observado. |

Amarrar a matriz à versão dos scripts candidatos e executar o máximo possível
nos ambientes acessíveis. Se faltar um runner, executar as fixtures
portáveis e o parser ou shell em ambiente disponível e registrar a parte
pendente. Fixtures simulam Docker para verificar argumentos, retornos e
efeitos observáveis no host. Docker Desktop local é a prova de emulação,
bind efetivo e publicação de portas do host. A aprovação de Bill já permite
publicar os scripts com essa homologação complementar em aberto. Uma falha
confirmada que impeça o percurso oferecido ou comprometa integridade, dados
ou exclusão de escritores exige correção antes de publicar.
[Limitações dos runners macOS arm64](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#limitations-for-arm64-macos-runners) ·
[Docker Desktop em VM Windows](https://docs.docker.com/desktop/setup/vm-vdi/)

### Execução por ambiente

- [ ] Completar a matriz Linux x86-64 em Engine descartável.
- [ ] Executar os testes disponíveis do adaptador macOS arm64 e registrar a
  cobertura na ficha da tag.
- [ ] Executar os testes disponíveis do adaptador Windows x64 e registrar a
  cobertura na ficha da tag.
- [ ] Completar a homologação complementar em Mac Apple Silicon com
  Docker Desktop local.
- [ ] Completar a homologação complementar em Windows 11 x64 com Docker
  Desktop local.

### Critérios da candidata

Antes da promoção, conferir as seguintes provas.

- [ ] Identidade da imagem, versão, plataforma, SBOM/scan e testes Linux
  aplicáveis sobre a candidata exata.
- [ ] Ambos os scripts empacotados, integridade conferida e fixtures
  executadas para procedência, preflight e recusas sem alterações. Registrar
  testes de cada host e a cobertura possível para aquela tag.
- [ ] Recuperação Linux entre candidatas e instruções de uso, requisitos e
  limites coerentes com a matriz. Reservar texto de instalação pública para
  as plataformas com asset publicado.
- [ ] Revisão B13 do histórico tornado público, descrição pública do
  repositório atualizada e `AGENTS.md` corrigido, com a decisão de
  publicação registrada. `AGENTS.md` foi atualizado em 11/12 com o
  repositório público, a conta dona e as lacunas de credencial; B13 e a
  descrição continuam pendentes.

No resumo da execução, relacionar cada falha testada ao ponto em que a
operação para. Hash, atestação ou dependência divergentes param antes de
pull, claim e gravação de estado. Falha de execução da plataforma após o
pull mantém a configuração e o registro saudável intactos. Falha após
começar a troca preserva o último `deployment.lock` saudável e deixa
evidência suficiente para retomar ou recuperar. Registrar o comando,
artefato, ambiente, resultado observado e a referência para a prova.

## Fase 5 — Promover os artefatos e habilitar a página

### Preparação de credenciais e identidade

Estas tarefas vêm antes da promoção e não publicam imagem, tag ou release.
As que envolvem credencial são do operador ou exigem autorização explícita
dele. As duas credenciais foram decididas em 11/12 e estão registradas como
tarefas do operador em
[Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4);
aqui fica o detalhe da execução na promoção.

- [ ] **Docker Hub.** Executar `docker login` na máquina de ensaio com a conta
  `pbeanlabs`, pelo próprio operador, sem expor o token em flag, log ou
  plano. Confirmar o usuário autenticado pelo host registrado em
  `~/.docker/config.json` e verificar a permissão de push no namespace
  pretendido com um push de prova em tag descartável, removida em seguida; se
  Bill preferir não publicar nada antes do B13, registrar a verificação como
  pendente. O nome canônico do repositório da imagem foi decidido em 11/12 e
  está registrado em
  [releasing.md](../releasing.md#docker-image-and-installation-bundle-registry);
  o alvo do push de prova é `docker.io/pbeanlabs/percival`.
- [ ] **Token de API da conta dona.** Autenticar o `gh` também como
  `p-bean-labs`, com escopos `repo` e `workflow`, para criar e alterar
  workflows, segredos, ambiente protegido e releases. Sem esse token, essas
  ações ficam com o operador. Registrar a conta publicadora em
  [releasing.md](../releasing.md#docker-image-and-installation-bundle-registry).
- [ ] **Segredos e ambiente protegido.** A rotina de publicação vive em
  `p-bean-labs/positronic-apps`, por decisão de Bill em 11/12; criar ali o
  ambiente protegido de release, com
  aprovação exigida e escopo mínimo, contendo as credenciais de push do
  Docker Hub e o token de atestação. Nenhum segredo entra em commit, log,
  plano ou conversa.
- [ ] **Permissões de Actions.** Confirmar, com a conta dona, as permissões de
  workflow do repositório da rotina, a criação de tags e releases e a
  política de atestação. Hoje a API de permissões responde 403 para
  `bill-kopp-ai-dev`.
- [ ] **Repositório do bundle em SHA-256.** Inicializar o conteúdo de
  `p-bean-labs/positronic-apps` com `git init --object-format=sha256`, já que
  o repositório anuncia esse formato, e confirmar um push de prova antes de
  gerar o bundle e o workflow atestador.
- [x] **Identidade de escrita.** Os remotes `origin` do produto e da IaC
  apontam para `git@github.com-pblabs:p-bean-labs/…` desde 11/12, por decisão
  de Bill, e o site permanece em
  `git@github.com:bill-kopp-ai-dev/pblabs-landing-pages.git`. A identidade
  publicadora de cada artefato é registrada junto com o token da conta dona.

### Promoção

- [ ] Preparar a rotina protegida de publicação, referenciando o artefato da
  execução candidata. Conferir seu hash, recarregar, verificar image ID e
  aplicar a tag local da imagem sem reconstrução. A rotina vive em
  `p-bean-labs/positronic-apps`, por decisão de Bill em 11/12, e publica em
  `docker.io/pbeanlabs/percival`, conforme
  [releasing.md](../releasing.md#docker-image-and-installation-bundle-registry).
- [ ] Submeter a candidata exata e as evidências aplicáveis ao B13 de Bill
  antes da publicação.
- [ ] Publicar o build verificado no Docker Hub e obter o digest do manifesto.
- [ ] Em cliente limpo, com credenciais de registry ausentes, puxar
  anonimamente por `tag@sha256:…` com a plataforma OCI explícita e
  confirmar imagem e startup. Só a referência homologada alimenta o bundle. Se o pull ou o
  smoke público falhar, registrar a publicação como pendente de homologação.
- [ ] Gerar os scripts e o bundle com o digest homologado, a versão e a tag
  explícitas. Depois da autorização para a tag, atestar o bundle no
  workflow em `refs/tags/v<versão>`, conforme A-011, em
  `p-bean-labs/positronic-apps`. Conferir que os metadados do bundle
  registram a revisão IaC prevista e a revisão do produto aprovada; a tag
  identifica os bytes publicados.
- [ ] Rodar a matriz aplicável antes da publicação com os
  mesmos arquivos do workflow enquanto a release estiver em rascunho.
  Registrar execução, tentativa, ID do artefato e hashes SHA-256.
- [ ] Publicar a release imutável com os dois scripts, bundle, instruções e
  sidecar de atestação se o perfil sem conta precisar dele.
- [ ] Verificar URLs públicas, hashes e atestação em perfil limpo,
  completando o percurso Linux da
  matriz. Se a aquisição pública falhar, registrar a etapa exata e manter
  a troca do aviso pendente. Corrigir bytes publicados em versão nova.
- [ ] Registrar um único conjunto de resultados da tag no Plano 02 e referenciá-lo
  nas notas do produto e no site. Separar download público de cada
  script e do bundle, pull da imagem, execução do instalador,
  prontidão, login, persistência, restart, reexecução e recuperação.
  Registrar tamanho, prazo vencido e última etapa observada quando
  um ensaio expirar. Um cache validado pelo mesmo hash serve à prova
  com aqueles bytes. O download público precisa de evidência própria.
  [Execução do Plano 01](../../../positronic-bean-IaC/docs/plans/01-positronic-instalacao-maquina-usuario.md#execução-registrada)
- [ ] Após Bill autorizar a troca do aviso, atualizar `Download.astro`, o
  schema de conteúdo, `ptbr.md` e a FAQ conforme o Plano 02. Cada alvo
  com asset publicado recebe comando, URL de tag, SHA-256, referência
  OCI, requisitos de host e próximo passo na WebUI. A página informa a
  cobertura parcial de Docker Desktop onde se aplicar. O user agent
  sugere a aba e o instalador valida o host.
- [ ] Conferir foco, Escape, seleção da aba e cópia pelo teclado. Em
  diretório descartável, executar
  a aquisição e a conferência de hash a partir dos comandos copiados.
  Rodar `pnpm --filter @pblabs/percival` com `check`, `run audit`, `build`
  e `test` para a interação alterada.

## Registro de execução

A implementação começa pela Fase 0. O produto prepara o build e a
interface de inspeção da credencial. A IaC pode preparar o bundle, o
preflight e o Compose com fixtures em paralelo. O ensaio integrado reúne
a imagem preservada e os assets gerados, antes da recuperação entre duas
candidatas. Cada lote registra aqui SHAs, comandos e resultados
reutilizáveis. Os IDs, digests e limites da release publicada ficam na ficha
da tag do Plano 02, com referência única a partir dos planos afetados.

A revisão de 11/12 conferiu o código e os contratos dos três checkouts.

### Fase 0 — 2026-12-11

**Bases e árvores usadas**

| Workspace | Base | Estado |
|---|---|---|
| Produto | `209f3062cc797eb0eb19c7294e231a17e42bcbba` | Identidade pública e labels OCI. Árvore limpa sobre a base revisada `9fe3ceb6b29b7aa0bef936a4a7a4d6cd3100c584`. |
| IaC | `6b1b484cc44b2f54dd88b8f97975e41930f3c081` + `0a4b9b43bfaaa91115eca9965fe23759e7b1ebac` | Código de `bootstrap/`, `scripts/`, `compose/` e `tests/` igual a `6b1b484c`; o segundo commit traz o Plano 01 e o Plano 02 reescritos. |
| Site | `5627f12ae03cf637ac4d012da238498763fea223` | Árvore limpa. `/ptbr` não foi alterado nesta fase. |

A candidata foi construída numa worktree limpa e exclusiva
(`git worktree add --detach .worktrees/209f3062`), nunca na árvore de
trabalho. Nada foi enviado a nenhum remoto: `origin/main` do produto continua
em `9fe3ceb6` e a IaC local está dois commits à frente de `origin/main`. Os
scripts de checkout continuam instalando `nanobot-ai` do PyPI upstream e não
mudam nesta fase.

**Identidade pública confirmada**

| Papel | Identidade | Estado em 11/12/2026 |
|---|---|---|
| Repositório de origem | `p-bean-labs/percival` (id `1188236610`, node `R_kgDORtMNQg`) | Público, `main`. Mesmo repositório antes `bill-kopp-ai-dev/nanobot`. |
| Registro das imagens | namespace Docker Hub `pbeanlabs` | Conta de usuário de Bill Kopp, 0 repositórios públicos. |
| Repositório do bundle | `p-bean-labs/positronic-apps` (id `1492901350`, node `R_kgDOWPvd5g`) | Público, criado em 11/12, sem commits no início da fase. Recebe as imagens dos agentes e dos servidores MCP, o bundle do instalador e o workflow atestador. |
| Repositório da IaC | `p-bean-labs/positronic-bean-IaC` (id `1470118955`, node `R_kgDOV6A8Kw`) | Privado. A revisão vai nos metadados do bundle. |

O registro completo está em
[releasing.md](../releasing.md#docker-image-and-installation-bundle-registry).
O `org.opencontainers.image.source` e o `documentation` do gateway e do
broker passaram a apontar para `p-bean-labs/percival`; o label de documentação
do broker deixou de apontar para `docs/deployment.md`, que não existe, e
passou a `docs/operate/deployment.md`. O script de build e os clones de
fixture da CI foram alinhados ao mesmo owner.

**Ambiente inventariado**

- Host Linux x86-64 (kernel 7.3.6-17-omarchy), UID/GID 1000,
  `HOME=/home/bill`.
- Docker Engine 29.10.1 (cliente e servidor), `linux/x86_64`, Engine ID
  `3ff6ad9a-7b61-4001-847a-8bffd1742cc7`, contexto `default`
  (`unix:///var/run/docker.sock`) e `desktop-linux`; Compose v5.8.1; buildx
  v0.39.0; sem `docker-compose` v1.
- bash 5.3.20; Python 3.14.10 em `/usr/bin/python3` e 3.11 em
  `~/.local/bin`; **sem `python3.12`** no PATH, com um 3.12.14 gerenciado pelo
  `uv` em `~/.local/share/uv/python/`;
  `uv` presente; `gh` autenticado como `bill-kopp-ai-dev`; `jq`,
  `shasum` e `sha256sum` presentes; **sem `shellcheck`** e **sem `pwsh`**.
- Esta máquina roda um Percival vivo: `nanobot-nanobot-gateway-1` publica
  `127.0.0.1:18790` e `127.0.0.1:8765`, com o broker e seis containers
  `positronic-mcp-*`; o estado real está em `~/.percival` e `~/.nanobot`.
  Ensaio com mutação exige o Engine descartável e portas de host livres; a
  porta ocupada é o teste natural de recusa. Em 11/12 Bill autorizou remover
  essa instância para os ensaios; ver
  [Decisões das restrições da Fase 0](#decisões-das-restrições-da-fase-0--2026-12-11).
- O `.venv` do checkout está quebrado (aponta para `/usr/local/bin/python3`,
  inexistente, e é root) e `uv run --no-sync` falha. O lint desta fase rodou
  com `uv tool run --from ruff==0.16.10 ruff check .`, a versão do `uv.lock`.

**Build local**

`python3 scripts/percival-docker-build.py gateway` na worktree limpa do SHA
`209f3062` produziu `percival-gateway:0.2.0-209f306`, image ID
`sha256:6351ebd2ee03a422b280d12ae965bb61f9f1e4fbd38e364872315c35a4cec3a1`,
plataforma `linux/amd64`, `VERSION=0.2.0` vinda de `project.version` e
revisão completa `209f3062cc797eb0eb19c7294e231a17e42bcbba` nos labels. O
registro traz as quatro bases fixadas por digest, os hashes de `uv.lock`,
`webui/package-lock.json` e de `channel-locks/*` e o contexto de 22,24 MB. O
script validou os labels da imagem e `nanobot --version` responde `v0.2.0`,
igual ao `project.version`. O `repoDigests` registrado aqui é o digest local
da imagem, não o digest de um manifesto publicado.

**Fixtures e recuperação**

`scripts/percival-disposable-env.sh` cria um HOME descartável e um Engine
descartável `docker:27.5.1-dind` fixado por digest, com socket Unix visível
no host e o HOME montado no mesmo caminho dentro do container, para que o bind
resolvido pelo Engine interno seja o mesmo diretório que o host enxerga.
`up`, `status` e `down` falam sempre com o daemon externo (contexto padrão
ou `--outer-host`) e ignoram `DOCKER_HOST`/`DOCKER_CONTEXT` herdados.

Exercício desta fase: `up` → Engine `27.5.1` alcançado pelo socket do host →
`alpine:3.20` puxado dentro do Engine descartável → container interno escreve
em `$HOME/.percival` e o host lê o mesmo arquivo → `status` de dentro do
shell de ensaio → `down --purge-home` recusado de dentro do ensaio, porque o
HOME corrente é o HOME descartável, e aceito a partir de um shell normal,
removendo container e diretório. Recusas verificadas: HOME real,
`~/.percival` e `~/.nanobot` recusados como HOME descartável, e remoção de
container que não é do fixture recusada, sem tocar no gateway vivo.

Recuperação: `status` relata o container e o Engine; `down` remove apenas o
container com o label `io.percival.fixture=disposable-engine`; `--purge-home`
só apaga um diretório com o marcador `.percival-disposable-home` e nunca o
HOME do operador.

**Pendências para o operador**

1. Permissão de push no Docker Hub: `~/.docker/config.json` está sem
   `auths` e o store do Docker Desktop (`credsStore: desktop`) responde
   `{}`. Docker Hub autentica por token, não por SSH; o SSH desta máquina é o
   do GitHub. Verificar com `docker login` do próprio operador. O nome
   canônico do repositório da imagem foi decidido em 11/12
   (`docker.io/pbeanlabs/percival`). A preparação de credenciais está em
   [Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4),
   com o detalhe de execução na
   [Fase 5](#fase-5--promover-os-artefatos-e-habilitar-a-página).
2. `p-bean-labs/percival` está público com o histórico inteiro do repositório
   privado. O B13 pede a revisão desse histórico.
3. A descrição pública do repositório ainda é a do upstream ("🐈 nanobot: The
   Ultra-Lightweight OpenClaw").
4. **Resolvido em 11/12.** `AGENTS.md` foi atualizado com o repositório
   público, a conta dona `p-bean-labs`, as duas identidades SSH e as lacunas
   de credencial.
5. O workflow atestador entra em
   `p-bean-labs/positronic-apps/.github/workflows/attest-bundle.yml` na
   Fase 2, junto com a rotina de promoção; os valores de confiança ficam em
   [releasing.md](../releasing.md#docker-image-and-installation-bundle-registry).
6. **Resolvido em 11/12.** O tema `.obsidian/themes/Omarchy/theme.css` foi
   commitado na IaC (`513ab76…`) por pedido de Bill; reversível com
   `git revert`.


Build, instalação, execução da matriz, publicação e troca da página
seguem pendentes.

### Revisão de identidade e credenciais — 2026-12-11

**Contas e chaves verificadas**

| Host SSH | Chave local | Impressão digital | Conta GitHub | Papel |
|---|---|---|---|---|
| `github.com` | `~/.ssh/id_ed25519` | `SHA256:qA9jaUfGrkux2X3OZn9SX1Q9OmgSoRH93GABqneJx80` | `bill-kopp-ai-dev` (id `266513903`) | Push sem admin em `percival`, `positronic-bean-IaC` e `percival-osm`; leitura em `positronic-apps`. |
| `github.com-pblabs` | `~/.ssh/id_ed25519_pblabs` | `SHA256:bpNzS973I8lXpzspE5/DP1fXpJMyVb3i5qdtucoOodQ` | `p-bean-labs` (id `281259585`, conta de usuário) | Dona dos quatro repositórios. |

A conta `bill-kopp-ai-dev` tem duas chaves registradas: `positronic-pc`
(id `163303162`, `SHA256:bslzDzCx02E2DtvHtvjC/Xe89XjRANb+uoH0qli5Qyo`, sem
chave privada nesta máquina) e `omarchy-main` (id `163908097`, a chave em
uso). A chave `p-bean-labs` está registrada na conta dona, não na pessoal.

**Decisão e efeito**

Por decisão de Bill em 11/12, os remotes `origin` do produto e da IaC passaram
a `git@github.com-pblabs:p-bean-labs/percival.git` e
`git@github.com-pblabs:p-bean-labs/positronic-bean-IaC.git`. O site continua em
`git@github.com:bill-kopp-ai-dev/pblabs-landing-pages.git`, porque a chave da
conta dona não tem acesso a esse repositório privado. `git fetch` e
`git push --dry-run` funcionaram pelos dois novos remotes; nenhum branch de
prova foi criado e nada foi enviado.

**Lacunas que permanecem**

O `gh` autentica apenas como `bill-kopp-ai-dev`, sem escopo `workflow`, e a
API de permissões de Actions de `p-bean-labs/percival` responde 403 para essa
conta. `p-bean-labs/positronic-apps` anuncia `object-format=sha256` e recusa
push SHA-1. Não há credencial do Docker Hub na máquina. As tarefas
preparatórias correspondentes estão em
[Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4),
com o detalhe de execução na
[Fase 5](#fase-5--promover-os-artefatos-e-habilitar-a-página).

### Nome canônico da imagem e rotina de promoção — 2026-12-11

**Decisões de Bill**

- O nome canônico do repositório da imagem do gateway é
  `docker.io/pbeanlabs/percival`; o broker permanece
  `docker.io/pbeanlabs/percival-mcp-broker`.
- A rotina protegida de promoção da imagem e o workflow atestador do bundle
  vivem em `p-bean-labs/positronic-apps`, com o atestador em
  `.github/workflows/attest-bundle.yml`.

**Evidência do alvo**

`https://hub.docker.com/v2/repositories/pbeanlabs/` respondeu 200 com
`count: 0` em consulta anônima, e `pbeanlabs/percival`,
`pbeanlabs/percival-gateway` e `pbeanlabs/percival-mcp-broker` responderam
404. O namespace existe e não tem repositório público. A permissão de push
continua não verificada: não há credencial do Docker Hub nesta máquina e o
Docker Hub autentica por token.

**Efeito da unificação**

`AGENTS.md` e
[releasing.md](../releasing.md#docker-image-and-installation-bundle-registry)
passam a registrar `docker.io/pbeanlabs/percival` e o caminho fixo do
atestador. As tags locais — `percival-gateway:ci` na CI e
`percival-gateway:0.2.0-209f306`, a candidata desta fase — continuam nomes
locais e não mudam a identidade da imagem já construída. O Compose de
distribuição, o bundle e o guia, que ainda não existem, usam a referência
canônica quando forem criados. O exemplo de pull do Plano 02 da IaC já usa
`percival` e permanece válido; nada foi alterado na IaC.

**O que resta**

A verificação da permissão de push, com `docker login` do operador, agora
registrada como tarefa em
[Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4),
e a criação dos dois workflows nas Fases 2 e 5.

### Decisões das restrições da Fase 0 — 2026-12-11

**Decisões de Bill**

1. **Portas do core.** O instalador não aceita portas de host alternativas. Os
   ensaios usam `127.0.0.1:18790` e `127.0.0.1:8765`, e Bill autorizou remover
   o Percival vivo desta máquina, que existe apenas para testes.
2. **Python do bootstrap.** Vale a faixa do produto (`requires-python >= 3.11`),
   com 3.12 como referência testada e 3.11 ensaiado antes de declarar o piso.
3. **Ambiente Python do checkout.** O `.venv` pode ser recriado.
4. **ShellCheck e PowerShell.** ShellCheck roda em container fixado por digest,
   sem alterar o host; a cobertura real de cada alvo vai para a ficha da tag e
   a matriz Windows continua dependente de runner.
5. **Credencial do Docker Hub.** `docker login` do operador antes da Fase 5,
   registrado como tarefa entre as Fases 1 e 4.
6. **Token de API da conta dona.** PAT de escopo mínimo (`repo` e `workflow`),
   usado só no momento da ação, registrado como tarefa no plano.

**Efeito no plano**

As quatro restrições decididas passam a `[x]` com a decisão registrada. A
restrição de portas deixa de prever portas alternativas: a remoção autorizada
do Percival vivo libera as portas canônicas, a recusa por porta ocupada
continua obrigatória e o fixture precisa expor o gateway interno no loopback
do host, porque o `--publish` atual publica portas do container do Engine
descartável e não alcança um gateway ligado ao loopback interno. A remoção
alcança os containers da instância, identificando a propriedade pelos labels e
pelo estado do manager, preserva `~/.percival` e `~/.nanobot` e não edita
estado à mão; restaurar a instância depois da campanha é decisão separada do
operador. As duas credenciais ganharam tarefas próprias em
[Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4).

**O que não foi executado**

Nenhuma das ações autorizadas foi executada nesta revisão: o Percival vivo
continua em execução, o `.venv` continua quebrado e não há credencial do
Docker Hub nem token da conta dona na máquina. A remoção e a recriação
acontecem quando a fase que precisa delas começar, com registro próprio.

**O que permanece aberto**

A revisão B13 do histórico tornado público e a descrição pública de
`p-bean-labs/percival`, que Bill não decidiu nesta rodada. Continuam como
registro, sem decisão pendente, o Engine que prova cada etapa, o repositório
do bundle em SHA-256 e a regra de ensaio com mutação só no ambiente
descartável.

### Fase 1 — Candidata construída — 2026-12-11

**Candidata**

| Campo | Valor |
|---|---|
| Tag local | `percival-gateway:0.2.0-97396de` |
| Image ID | `sha256:04c5eadfdd5b64452c43332685d4eecb9a0492fad7325a02d5eb1774dc159afa` |
| Plataforma | `linux/amd64` (Engine 29.10.1 do host) |
| `VERSION` | `0.2.0`, lido de `project.version` em `pyproject.toml` |
| `GIT_SHA` | `97396ded9b6623379227cb3895c5217d689bee9e`, completo |
| Bases | quatro `FROM` fixados por digest, sem tag flutuante |
| Locks | 16 arquivos: `uv.lock`, `webui/package-lock.json`, `channel-locks/manifest.json` e os 13 `channel-locks/*.txt` |
| Contexto | 22,24 MB |
| Artefato transportável | `.worktrees/artifact-97396de/percival-gateway-0.2.0-97396de.tar`, SHA-256 `151ef6b4…` |

**Como foi construída**

A candidata saiu de uma worktree exclusiva e limpa
(`git worktree add --detach .worktrees/97396de` no SHA `97396ded`), nunca
da árvore de trabalho. O registro do build foi gravado em
`.worktrees/build-97396de.json`, fora do checkout, para que o diretório
exclusivo permaneça com a árvore limpa que o próprio script exige. O comando
foi `python3 scripts/percival-docker-build.py gateway`, executado dentro da
worktree: o script leu `project.version`, tomou `git rev-parse HEAD` como
revisão, recusou a árvore suja e a tag existente, fixou as quatro bases por
digest, construiu em `linux/amd64`, validou os labels OCI e devolveu o
registro com image ID, plataforma e hashes dos locks.

A árvore permaneceu limpa durante e depois do build, e a árvore de trabalho do
produto também. Nenhum arquivo rastreado mudou.

**Verificações independentes**

`docker image inspect` confirma `linux/amd64`, image ID
`sha256:04c5eadf…`, `org.opencontainers.image.version=0.2.0`,
`org.opencontainers.image.revision=97396ded9b6623379227cb3895c5217d689bee9e`,
`source` e `documentation` apontando para `p-bean-labs/percival`, título
`Percival Gateway`, licença `MIT`, vendor `Positronic Bean Labs`,
entrypoint `entrypoint.sh`, comando `status` e as portas 18790 e 8765
expostas. `nanobot --version` na imagem responde `v0.2.0`, igual ao rótulo e
ao `project.version`.

**Comparação com a candidata da Fase 0**

`Dockerfile`, `uv.lock`, `webui/package-lock.json`, `channel-locks/` e
`pyproject.toml` são byte a byte idênticos entre `209f3062` e `97396ded`:
as quatro bases e os 16 hashes de lock coincidem e o contexto também, com
22,24 MB. O image ID difere (`sha256:6351ebd2…` contra
`sha256:04c5eadf…`) porque o rótulo `org.opencontainers.image.revision`
carrega a revisão, que é o que distingue as duas candidatas. O digest
registrado no `repoDigests` é o digest local da imagem, não o de um manifesto
publicado.

**O que não foi executado**

Esta entrada cobre apenas a construção da candidata. Não foram gerados o
artefato transportável (`docker image save`/`load`) nem o manifesto de CI,
não houve scan de release, não houve smoke no Engine descartável, não houve
ativação do Compose pelas portas canônicas e não houve push, tag ou
publicação: o `origin/main` do produto continua em `9fe3ceb6`. A credencial
do Docker Hub e o token da conta dona continuam ausentes, na
[Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4).

### Fase 1 — Artefato transportável e identidades — 2026-12-11

**Artefato preservado**

| Campo | Valor |
|---|---|
| Caminho | `.worktrees/artifact-97396de/percival-gateway-0.2.0-97396de.tar` |
| SHA-256 do arquivo | `151ef6b40682dad5f73c0f0a9aae3b4861aa97a7786a0dd38d236f6fcd4ffaa2` |
| Tamanho | 260387840 bytes (248,3 MiB) |
| Formato | OCI image layout, produzido por `docker image save` |
| Conteúdo | `index.json`, `oci-layout`, `manifest.json` e 32 blobs `blobs/sha256/*` |
| Camadas | 25 |

O artefato saiu da candidata `percival-gateway:0.2.0-97396de`, no daemon do
host, e é a imagem que o teste integrado, o scan e a promoção devem
apontar. Ele fica fora do checkout, em `.worktrees/`, que é ignorado pelo
git: o tar não entra em commit.

**As três identidades, separadas**

O plano pede três valores distintos. Os três foram medidos e não coincidem:

| Identidade | Valor | O que é |
|---|---|---|
| SHA-256 do arquivo | `151ef6b40682dad5f73c0f0a9aae3b4861aa97a7786a0dd38d236f6fcd4ffaa2` | O tar, byte a byte. Muda a cada `save`, mesmo com a mesma imagem. |
| Image ID no host | `sha256:04c5eadfdd5b64452c43332685d4eecb9a0492fad7325a02d5eb1774dc159afa` | Com o `containerd` image store do Engine 29.10.1, é o digest do índice OCI, não o da configuração. |
| Digest da configuração | `sha256:f2a8fcc674ad0c3b02f11cd32a0bfff2b22503779c5980bbc6af743a4aec9a3e` | A configuração da imagem, estável entre engines e entre `save`/`load`/`pull`. |

O ponto que o registro precisa fixar: **o image ID reportado pelo daemon não é
a identidade da configuração**. O Engine 29.10.1, com `containerd` image
store, reporta `sha256:04c5eadf…`, que é o digest do índice OCI; o Engine
27.5.1, com o store clássico `overlay2`, reporta `sha256:f2a8fcc674ad…`, que
é o digest da configuração. A mesma imagem aparece com dois image IDs em
daemons diferentes. O digest da configuração é o valor comparável entre
engines, e é ele que o registro carrega.

O digest do manifesto publicado ainda não existe: nada foi publicado. O
registro reserva o campo para o digest real, que só aparece depois da
promoção na Fase 5.

**Carga e pull por digest no Engine descartável**

O ensaio rodou no fixture `percival-disposable-env.sh`, com Engine 27.5.1
isolado e HOME descartável, nunca no daemon do host:

1. `docker image load` do tar preservado: carregou
   `percival-gateway:0.2.0-97396de` com image ID
   `sha256:f2a8fcc674ad…`, os mesmos labels OCI, `linux/amd64` e
   `nanobot --version` respondendo `v0.2.0`.
2. `docker image rmi` removeu a imagem, deixando o store do Engine 27 sem a
   candidata, para que o pull não reusasse nada da carga anterior.
3. `docker pull` por digest, no registry descartável, devolveu o image ID
   `sha256:f2a8fcc674ad…`. O carregamento e o pull produziram a mesma
   identidade.

**Registry descartável e o caso do índice**

Para exercitar o caminho de pull por digest sem credencial real, o
`.worktrees/artifact-97396de` recebeu um `registry:2` dentro do Engine
descartável, publicado em `127.0.0.1:5000` no host. Nenhum registry externo
foi tocado: o `docker login` do Docker Hub continua pendente.

O push do host para o registry descartável expôs a diferença entre os dois
stores: com `containerd`, o registry devolveu um **índice** OCI
(`application/vnd.oci.image.index.v1+json`) com digest
`sha256:04c5eadfdd5b64452c43332685d4eecb9a0492fad7325a02d5eb1774dc159afa`, e o
push a partir do Engine 27, com store clássico, devolveu um manifesto único
(`application/vnd.docker.distribution.manifest.v2+json`) com digest
`sha256:2b9bceb6bd848b9e6e95b24ca72bf297ca0e25bab1270c1be498fcb51f1c9c20`.

No caso do índice, o manifesto selecionado para `linux/amd64` é
`sha256:645fae6a664eef64f63dce957fc3f0ce6887dbdb513b437303aef237afa4f7e9`
(5062 bytes), ao lado de um manifesto de atestação com platform
`unknown/unknown`. A configuração que esse manifesto referencia é
`sha256:f2a8fcc674ad0c3b02f11cd32a0bfff2b22503779c5980bbc6af743a4aec9a3e`, e o
blob baixado do registry, com o SHA-256 de seus bytes, dá exatamente
esse digest. A cadeia fecha: índice → manifesto `linux/amd64` → configuração,
e a configuração é a mesma do build e da carga.

**Estado do host depois do ensaio**

O fixture e o registry descartável foram derrubados com
`down --purge-home`, sem resíduo: nenhum container com o label do fixture, a
porta `127.0.0.1:5000` fechada e o HOME descartável removido. As duas tags de
teste que o push tinha criado no daemon do host foram removidas. O Percival
vivo continuou em execução e saudável nas portas `127.0.0.1:18790` e
`127.0.0.1:8765`, com o broker e os seis containers `positronic-mcp-*`, e
`~/.percival` e `~/.nanobot` seguem intactos. A candidata
`percival-gateway:0.2.0-97396de` permanece no daemon do host, e o tar
preservado continua com o mesmo SHA-256 depois do teardown.

**O que não foi executado**

O digest do manifesto publicado continua sem valor: a promoção é Fase 5 e
depende do `docker login` do operador. Não houve scan de release, smoke nem
ativação do Compose. O registro completo do ensaio está em
`.worktrees/artifact-97396de/artifact-evidence.json`, fora do checkout.

### Fase 1 — Job Docker da CI, manifesto de build e checks da candidata — 2026-12-11

**Manifesto de build**

O `scripts/write_docker_ci_manifest.py` foi executado dentro da worktree da
candidata, com `--image percival-gateway:0.2.0-97396de`, `--source-sha
97396ded9b6623379227cb3895c5217d689bee9e` e os três locks (`uv.lock`,
`channel-locks`, `webui/package-lock.json`). O manifestador aceitou a
execução (exit 0) e gravou
`.worktrees/artifact-97396de/ci/gateway-build-manifest.json`
(SHA-256 `b33e644e7f86fe0417f14698c25278940ff13ab0b081303dde259e4160e51244`):

| Campo | Valor |
|---|---|
| Imagem | `percival-gateway:0.2.0-97396de` |
| Image ID | `sha256:04c5eadfdd5b64452c43332685d4eecb9a0492fad7325a02d5eb1774dc159afa` |
| Plataforma | `linux/amd64` |
| Revisão (`revision` e `source_sha`) | `97396ded9b6623379227cb3895c5217d689bee9e` |
| Versão | `0.2.0` |
| Bases fixadas | `node:24-trixie-slim@sha256:c83040f7…`, `ghcr.io/astral-sh/uv:0.9.30-python3.12-trixie-slim@sha256:41eb2281…`, `debian:trixie-slim@sha256:f6b08b09…` (duas `FROM`) |
| Locks | `uv.lock` `374e2bb3…`, `channel-locks` `8c70128d…`, `webui/package-lock.json` `f0e59130…` |

Os campos validados pelo manifestador são exatamente esses: a plataforma tem
de ser `linux/amd64`, o rótulo de revisão tem de igualar o SHA de origem e o
rótulo de versão não pode ser placeholder. O `repo_digests` do manifesto é o
digest local da imagem, não o de um manifesto publicado.

**Auditoria do contexto de build**

`scripts/check_docker_context.py --budget-bytes 41943040` (exit 0) gravou
`.worktrees/artifact-97396de/ci/core-context.json`
(SHA-256 `33b9aa543e268c75b7c818e17590abf4981bb6714b5cc2268ae2740e63231221`),
com `passed: true`: 22.172.692 bytes, 1209 arquivos, 19 canaries e nenhum
vazado. O `sourceDiffSha256` é `e3b0c442…`, o hash do diff vazio, o que
confirma a worktree limpa. O contexto exportado **não** inclui o diretório
`tests/` do repositório: nenhuma das 1209 entradas começa com `tests/` — as
161 entradas que contêm `/tests/` são arquivos de teste do WebUI, em
`webui/src/tests/`, e dos canais. Por isso a correção de testes registrada
mais adiante não altera a imagem candidata.

**SBOM CycloneDX**

O SBOM foi gerado do artefato preservado, não do daemon: `syft`
`anchore/syft:v1.24.0@sha256:f65bc0bbd4821ec80e7127ce0eea3861833c29ab38cfe844e5c7adbe5ac7c404`
(linux/amd64), com `--network none`, lendo
`docker-archive:/scan/artifact.tar`. O resultado está em
`.worktrees/artifact-97396de/gateway-sbom.cdx.json` (2.044.519 bytes,
SHA-256 `dec76caed75135356f2c565c1d9654f77157d938d12f415522729096c14938ad`):
CycloneDX 1.6, serial `urn:uuid:158c382b-74dd-4f98-8f08-50254a36fba0`,
5125 componentes — 255 `library`, 4868 `file`, 1 `application` e 1
`operating-system` — e os labels OCI em `metadata.properties`, com
`org.opencontainers.image.revision=97396ded…` e
`org.opencontainers.image.version=0.2.0`.

**Igualdade de versão**

Os três valores conferem entre si sobre o mesmo artefato:

| Fonte | Valor |
|---|---|
| `pyproject.toml` (`project.version`) no SHA da candidata | `0.2.0` |
| Rótulo `org.opencontainers.image.version` na configuração | `0.2.0` |
| `nanobot --version` executado na imagem preservada | `🐈 nanobot v0.2.0` |

**Checks vinculados ao SHA da candidata**

O ambiente de verificação ficou fora do checkout: venv Python 3.12.14 em
`.worktrees/venv-97396de` para a worktree da candidata e
`.worktrees/venv-main` para a árvore principal, `bun` 1.3.6 para o WebUI e
`bun` 1.4.4 para o TUI, ambos via `mise`. Os logs estão em
`.worktrees/artifact-97396de/checks/`.

| Check | Resultado |
|---|---|
| `pytest` (suíte completa, `-n auto --dist loadfile`) | 9325 passed, 50 skipped, 7 warnings em 262,39 s no SHA da candidata, com 3 falhas e 3 erros de **coleta** (defeito herdado registrado adiante); nenhum teste de produto falhou. Após a correção: **9333 passed, 49 skipped**, cobertura 83,47 % (mínimo exigido 75 %) |
| `pytest tests/cli/test_commands.py` (serial) | 161 passed em 14,34 s, cobertura 83,82 % |
| `ruff check .` | `All checks passed!` |
| `basedpyright` | `0 errors, 0 warnings, 0 notes` |
| `compile_channel_locks --check` | `verified 13 hash-locked channel manifests` |
| `uv pip check` | 170 pacotes compatíveis |
| WebUI (`bun install --frozen-lockfile`, `lint`, `test:coverage`, `build`) | lint e build limpos; **155 arquivos e 2655 testes verdes** em 74,81 s |
| TUI (`bun install --frozen-lockfile`, `check`, `test`, `build`, notas e pacote) | `tsc --noEmit` limpo, build e pacote `linux-x64` gerados, **268 pass, 7 skip, 0 fail** (275 testes em 32 arquivos) |
| Empacotamento (`uv build` + `twine check`) | `percival_ai-0.2.0.tar.gz` (SHA-256 `53abef3d…`) e `percival_ai-0.2.0-py3-none-any.whl` (SHA-256 `85cc18c1…`); `twine check` PASSED nos dois |
| Contrato de Compose (`tests/test_check_compose_contract.py`) | 6 passed |
| Imagem candidata | `import neonize, segno` OK, dependências imutáveis resolvidas sem rede, `nanobot --version` OK, `docker compose config` do overlay bwrap validado (`cap_add` e `no-new-privileges:true` nos três serviços) |
| Regressão Remote SSH (`percival-remote-ssh-regression.py`) | exit 0: versão do cliente SSH na imagem, scan de host key, sonda de credencial e túnel de transporte |

Duas execuções concorrentes produziram falhas que não são do produto: a
primeira rodada de `bun run test:coverage` teve 4 timeouts de 5000 ms e a
primeira rodada do `pytest` paralelo teve conflito de arquivo `.coverage`
("database disk image is malformed"). Reexecutadas em máquina ociosa, as
duas suites ficaram verdes; `COVERAGE_FILE` isolado por execução evita a
colisão do `.coverage`.

**Gate KG**

O `kg-platform.yml` verde mais recente é o run `40955054971`, em
`0c303defb4a9622538061f1985ded6ab4d382961` (29/10, "KG platform matrix",
`success`). **Não existe run remoto no SHA da candidata**, porque a CI do
produto não roda desde 11/11. O run foi reaproveitado com os três elementos
que o plano exige — SHA, identidade do artefato e justificativa de
aplicabilidade:

- SHA do run `0c303def…`, SHA da candidata `97396ded…`, mesmo repositório e
  mesmo job `kg-platform.yml`;
- identidade do artefato: a candidata não altera nenhum path do gate, de
  modo que a evidência do run recai sobre a mesma árvore de código testada;
- aplicabilidade: `git diff --name-only 0c303def..97396ded` é **vazio** para
  a lista de paths do gate — `nanobot/agent/kg/**`,
  `nanobot/agent/tools/cm_*.py`, `nanobot/agent/tools/ak_*.py`,
  `nanobot/webui/kg_*.py`, `tests/kg/**`, `scripts/kg_platform_*.py` e o
  próprio `.github/workflows/kg-platform.yml`.

O gate também foi executado localmente no SHA da candidata, com o mesmo
resultado verde: `kg_platform_lock_smoke.py` (`single-process mutual
exclusion ok`, `cross-process lock ok (posix)`),
`kg_platform_modality_smoke.py` (`modality defaults ok`) e `pytest tests/kg`
com **128 passed, 2 skipped** (6,01 s), em backend de lock `posix`.

**A CI do produto não roda desde 11/11**

`gh api 'repos/p-bean-labs/percival/actions/runs?created=>2026-11-12T00:00:00Z'`
devolve `total_count: 0`. O último run é o `43009954018` (11/11,
`2e7d7f74…`, `success`); o workflow `Test Suite` está `active` e o
repositório não está arquivado nem desabilitado. Entre o SHA desse run e a
candidata há **88 commits**, com 275 arquivos alterados, entre eles paths que
disparariam o workflow (`nanobot/**`, `tests/**`, `Dockerfile`). A causa não
foi determinada e não é responsabilidade deste item; o efeito prático é que
não há run remoto para servir de evidência da candidata, e por isso todos os
checks aplicáveis do item foram executados localmente no SHA da candidata. O
`gh` autenticado é `bill-kopp-ai-dev`, sem escopo `workflow` e sem leitura de
check-runs nesse repositório: a consulta de permissões de Actions responde
403, o que impede apurar do lado da API o motivo da ausência de runs.

**Defeito herdado de coleta do `pytest` e correção**

A execução da suíte no SHA da candidata reprovou por coleta, não por
produto: `tests/session/test_comparison_baseline.py`,
`tests/session/test_sqlite_continuity.py` e
`tests/session/test_sqlite_prototype.py` importavam o helper como
`tests.session.comparison_baseline` e falhavam com `ModuleNotFoundError:
No module named 'tests.session'`.

Causa raiz provada: a dependência `linkpreview` (exigida por `neonize`, do
canal whatsapp) instala um pacote de nível superior `tests/` em
`site-packages`, que sombreia o diretório `tests/` do repositório durante a
coleta. Removendo `site-packages/tests`, os quatro testes passam, e o pin
`linkpreview==0.12.1` do lock do whatsapp também embarca `tests/` (11
arquivos), o que mostra que o defeito não é do ambiente de verificação. O
defeito é herdado de `6d28b922` (01/12), que já está em `origin/main`, e
`tests/session/test_*.py` não existiam em `2e7d7f74`, o último CI verde.

Correção: os três módulos importam o helper como `session.comparison_baseline`,
a mesma convenção já usada por `tests/agent/*`, que importam
`agent.session_helpers`. A alternativa `tests/__init__.py` foi testada e
rejeitada: ela impede o pytest de inserir o rootdir em `sys.path` e quebra a
coleta de 24 módulos que importam `agent.*`. A correção toca apenas arquivos
de teste, e o diretório `tests/` não entra no contexto de build da imagem.

Com a correção aplicada, a suíte completa passa: **9333 passed, 49 skipped,
7 warnings** em 134,92 s, cobertura 83,47 %, e Ruff e BasedPyright seguem
limpos. A árvore principal e a worktree da candidata têm o mesmo código de
produto — `git diff --stat 97396ded..HEAD -- nanobot/ webui/src tui/src` é
vazio —, e a diferença entre elas é o registro deste plano e os três imports
corrigidos.

**O que não foi executado**

O scan de release foi executado na entrada seguinte; não houve smoke no
Engine descartável, ativação do Compose pelas portas canônicas, push, tag ou
publicação: o `origin/main` do produto continua em `9fe3ceb6` e nada foi
enviado a nenhum remoto. O digest do manifesto publicado continua sem valor,
porque a promoção é Fase 5 e depende do `docker login` do operador, e o token
de API da conta dona continua ausente. As duas credenciais seguem na
[Preparação de credenciais do operador](#preparação-de-credenciais-do-operador-entre-as-fases-1-e-4).

### Fase 1 — Scan de release e triagem — 2026-12-11

**Scanner, base e alvo**

O scan de release usou o Trivy 0.77.0 nativo (`/usr/bin/trivy`), o scanner
padrão escolhido em R-11. A base de vulnerabilidades foi atualizada antes da
execução: `UpdatedAt 2026-12-11T19:05:46.652929043Z`, baixada em
`2026-12-11T20:49:01Z` de `mirror.gcr.io/aquasec/trivy-db:2`. O bundle de
checks de misconfiguration é a versão major 2, digest
`sha256:b591e9190cff4aa4e385b1a25bccfd9ecf178d3c77fd194e1410b7ce7e1df058`,
baixado em `2026-12-11T17:49:20Z`.

O alvo é a imagem preservada, não o daemon:
`trivy image --input .worktrees/artifact-97396de/percival-gateway-0.2.0-97396de.tar --offline-scan --scanners vuln,secret,misconfig --format json`,
com o tar de SHA-256
`151ef6b40682dad5f73c0f0a9aae3b4861aa97a7786a0dd38d236f6fcd4ffaa2`. O
próprio relatório identifica a imagem lida como o digest de configuração
`sha256:f2a8fcc674ad…`, o mesmo da candidata no host, e o SO como Debian
13.7. Uma segunda passagem, `--scanners license`, cobriu as licenças. O
scanner não recebeu socket do Docker e nada foi publicado.

**Resultado**

644 registros de vulnerabilidade: 609 no alvo `debian` e 35 em `python-pkg`,
com 398 identificadores distintos. Nenhum segredo e nenhuma misconfiguration,
e o Trivy não detectou arquivo de configuração na imagem. As licenças somam
1056 registros (943 do SO, 113 de Python); como em E16/E18, são registros do
scanner por pacote e licença, não conclusões legais, e a reconciliação
continua aberta.

O campo `Status` do Trivy precisa de leitura cuidadosa: para o alvo Debian,
`affected` e `fix_deferred` significam que a distribuição não publicou
correção, e `fixed` significa que existe uma versão corrigida — que a imagem
pode não conter. Por isso a triagem comparou a versão instalada com a versão
corrigida de cada achado, com comparação de versões Debian:

| Situação | Registros Debian | Registros Python |
|---|---|---|
| Sem correção publicada (`affected`, `fix_deferred`) | 359 | 0 |
| Versão instalada anterior à correção | 163 | 35 |
| Corrigido na versão instalada | 87 | 0 |

A exposição somada é de 557 registros (1 CRITICAL, 138 HIGH, 192 MEDIUM,
193 LOW, 33 UNKNOWN); os outros 87 já estão corrigidos na versão instalada.

**Herança da base e exposição introduzida pelo build**

A base fixada `debian:trixie-slim@sha256:f6b08b09…` foi escaneada com a mesma
base de vulnerabilidades para separar herança de build: a base registra 261
achados e a candidata 609. Duzentos e sessenta e um registros da candidata
são herdados da base com a mesma versão instalada; 348 não têm correspondência
na base, porque o build instala 43 pacotes que a base não tem — `git`,
`bubblewrap`, `libmagic1t64`, a pilha krb5, a pilha curl, o Perl e o
`openssh-client` compilado localmente.

O único CRITICAL exposto é `CVE-2026-60002` em `openssh-client
1:10.6p1-1+local1`, o cliente OpenSSH compilado do upstream 10.6p1 no build:
o advisory é do upstream e não há correção publicada. Os outros três CRITICAL
do `openssh-client` (`CVE-2016-1908`, `CVE-2023-28531`, `CVE-2023-38408`) têm
correção anterior à versão instalada e não são exposição. O VEX aprovado em
E21 é PURL-scoped e limitado a outros image IDs; ele não se transfere para
`sha256:f2a8fcc674ad…`.

As 35 dependências Python do produto vêm do `uv.lock`: `filelock 4.2.4`
(correção em 4.2.12 e 4.3.0), `lxml_html_clean 0.4.5` (0.4.7) e `soupsieve
2.10` (3.0.2 e 4.0.0), com 2 HIGH (`CVE-2026-126190`, `CVE-2026-126191`), 8
MEDIUM e 25 LOW. Atualizar esses pinos é mudança de lock, fora do escopo do
scan.

**A distribuição do produto e o matcher do scanner**

O advisory de `CVE-2026-49138` continua na base do Trivy de 11/12 sob o nome
da distribuição `nanobot-ai`, e a base não tem entrada para `percival-ai`: a
candidata instala `percival_ai-0.2.0.dist-info`, então o scanner não reporta
nada para a distribuição do próprio produto. Por E10, a versão corrigida desse
advisory é `0.2.1`, e a candidata está em `0.2.0`. O fix upstream `545294c`
("fix(web): keep safe fetch preflight streaming") é ancestral de `97396ded`,
então o código da candidata já o contém. Isto é efeito do matcher por nome
de distribuição, não prova de que o achado sumiu: a disposição é do owner, e
a triagem documentada não é waiver.

**Política aplicada**

D-4 (2026-11-30) mantém a CI atual com SBOM: não há severidade que reprove
o build e não há lista de exceções nesta etapa. R-11 mantém o Trivy como
scanner padrão, com todas as severidades e a base registrada, e diz que o
scan não aprova VEX, release ou promoção. A-008 exige que CVEs herdados da
imagem base sigam a postura por herança, sem alterar metadata para ocultar
achado e sem reaproveitar waiver de outra imagem. O scan de release, como
registrado aqui, cumpre R-11 e não substitui a disposição do owner sobre
`CVE-2026-60002`, sobre o advisory da própria distribuição e sobre os pinos
Python.

**Arquivos de evidência**

| Arquivo | Bytes | SHA-256 |
|---|---|---|
| `.worktrees/artifact-97396de/scan/gateway-trivy-vuln-secret-misconfig.json` | 3432218 | `46a8251f0194c7106d84d3c3fddf37ca655ca52e08885914d71b3b95d9e45197` |
| `.worktrees/artifact-97396de/scan/gateway-trivy-license.json` | 951845 | `c5236231335e8daa688bc593d2f8d77d9406ff420d8096f4090c507251ed761b` |
| `.worktrees/artifact-97396de/scan/base-debian-trixie-slim-trivy-vuln.json` | 1357812 | `320b4a29ad1bed5d38e2dd68f2392a1154dd1bcda798ee1fbaa0b1a516d10629` |
| `.worktrees/artifact-97396de/scan/triage-findings.csv` | 134922 | `7849e8697afa87c1af9216f61df6f59f85b00ec0328d45e98f496318258b8432` |
| `.worktrees/artifact-97396de/scan/triage-summary.json` | 3541 | `00195741664395aeb4c56fd8ea9748a8f395ef788cc229940da03057ad7258bd` |

Os arquivos ficam fora do checkout, em `.worktrees/`, e não entram no commit.

**O que não foi executado**

O scan não aprova VEX, release ou promoção, e o smoke no Engine descartável foi
conduzido na entrada seguinte; não houve ativação do Compose pelas portas
canônicas do host, push, tag ou publicação: o `origin/main` do produto continua
em `9fe3ceb6` e nada foi enviado a nenhum remoto. A disposição do owner sobre
os achados sem correção publicada, sobre o advisory da distribuição do produto
e sobre os pinos Python continua pendente.

### Fase 1 — Ensaio de instalação no Engine descartável — 2026-12-11

**Ferramenta e escopo**

O ensaio de instalação é o [script novo do produto](../../scripts/percival-install-smoke.py),
que carrega o módulo do smoke I2 e herda as provas de core: `process()` para
processo, init, UID/GID, capabilities e `no-new-privileges`, e
`permissions()` para propriedade do estado, recusa de root e setpriv. O
smoke I2 não foi alterado, e o ensaio não repete essas verificações — ele as
executa contra a candidata no formato de instalação.

O alvo é a imagem preservada, não um rebuild: o script confere o SHA-256 do
tar `151ef6b40682dad5f73c0f0a9aae3b4861aa97a7786a0dd38d236f6fcd4ffaa2`,
carrega esse tar no Engine descartável e confere os rótulos `version 0.2.0` e
`revision 97396ded…`. O Engine é um Docker Server 27.5.1 isolado, em container
`docker:27.5.1-dind` fixado por digest, com o diretório de ensaio montado no
mesmo caminho dentro e fora do container: o bind de estado resolvido pelo
Engine interno é o mesmo diretório que o host enxerga. O HOME de ensaio é
descartável; `~/.percival`, `~/.nanobot`, o Percival vivo e o contexto Docker
global não foram tocados.

**Compose de instalação e registry descartável**

O Compose de instalação da Fase 2 continua sendo entrega da Fase 2, na IaC.
O ensaio usou uma cópia de ensaio do mesmo formato, gerada pelo script:
gateway e CLI com a mesma referência `tag@sha256:…` e `platform:
linux/amd64`, um único bind de estado em `/home/nanobot/.percival` em
formato longo com `create_host_path: false`, portas `127.0.0.1:18790` e
`127.0.0.1:8765`, `init: true`, raiz somente leitura, tmpfs,
`no-new-privileges`, usuário `1000:1000`, `mem_limit 2048m` e `memswap_limit
2560m`, parada graciosa de 60 s, e sem `build:` nem socket Docker.

O pull por digest foi ensaiado num registry descartável (`registry:2.8.3`) com
identidade de teste: a candidata foi publicada em
`127.0.0.1:5000/percival-rehearsal/percival-gateway:0.2.0`, sem credencial e
sem o namespace de produção. O registry devolveu um manifesto
`application/vnd.docker.distribution.manifest.v2+json` — não um índice — de
digest `sha256:2b9bceb6…`, e o `config` que ele referencia é o digest de
configuração `sha256:f2a8fcc674ad…` da candidata. As cópias locais foram
removidas antes do pull, e o pull por digest reproduziu o mesmo image ID
`sha256:f2a8fcc674ad…`.

**Propriedades verificadas**

O contrato do Compose renderizado foi conferido antes de qualquer ativação, e
o comportamento foi conferido no container em execução:

- bind de estado único em `/home/nanobot/.percival`, do tipo bind, e nenhuma
  outra montagem; a política `create_host_path: false` foi provada pelo
  comportamento — um estado ausente faz a ativação falhar em vez de ser
  criado pelo daemon;
- usuário `1000:1000` effective, com `init: true`, capabilities zeradas e
  `no-new-privileges`, pelas provas herdadas do I2;
- raiz somente leitura (`ReadonlyRootfs`), conferido no container;
- portas publicadas só em loopback (`HostIp 127.0.0.1` em 18790 e 8765), e o
  endpoint de saúde respondendo no loopback do Engine;
- ausência de socket Docker no gateway: nenhuma montagem do socket, sem
  binário `docker` na imagem e sem `/var/run/docker.sock` no container;
- CLI no perfil explícito `cli`, execução pontual, sem portas, healthcheck ou
  restart, rodando como `1000` sobre o mesmo bind de estado;
- parada graciosa: `compose stop` encerra o gateway com código de saída 0,
  `Init` verdadeiro e `StopSignal` `SIGTERM`, sem SIGKILL (0,72 s).

**Resposta 503 com o WebSocket requerido indisponível**

O listener exigido e indisponível foi reproduzido na candidata viva: com o
canal WebSocket habilitado e um caminho de socket que o container não pode
criar, o canal fica em `failed` e o endpoint de saúde responde **HTTP 503**
com `{"status": "degraded", "process": "alive", "ready": false,
"websocket": "failed"}`. Depois de restaurar a configuração, a mesma rota
volta a responder 200. Esse é o contrato dos testes existentes:
`tests/cli/test_gateway_runtime.py::test_gateway_readiness_is_degraded_when_required_websocket_is_unavailable`
e `tests/cli/test_commands.py::test_gateway_health_endpoint_binds_and_serves_expected_responses`
passaram no checkout (3 testes, 1,65 s) e a mesma expectativa foi observada
no container da candidata.

**Achado lateral**

Ao tentar produzir o caso do listener por uma porta fora da faixa válida, o
gateway encerrou com `ValueError: Port out of range 0-65535` em
`nanobot/cli/webui_support.py:446`, dentro de `_webui_endpoint_reachable`:
`urlparse(...).port` levanta `ValueError` e o caminho de inicialização não a
trata. A falha é real e reproduzível, mas está fora do escopo desta task e
não foi corrigida aqui; ela precisa de decisão e de um teste próprio.

**Arquivos de evidência**

| Arquivo | Bytes | SHA-256 |
|---|---|---|
| `.worktrees/artifact-97396de/install/install-results.json` | 3903 | `10aa67eb4a952de8de0b30a71612c9f9138af845f874cc894aa56f8ad6b54f1f` |
| `.worktrees/artifact-97396de/install/install-compose.yml` | 1759 | `7adffd3075cecba115134a47100498cc3b75f03a37f2a9201195e0c572a06e7e` |
| `.worktrees/artifact-97396de/install/install-compose.rendered.json` | 2712 | `ad78573ab3ebb2a147b5dbad1887e770d2a04840a3885e4e1346d7c52096b8bc` |
| `.worktrees/artifact-97396de/install/install-run.log` | 1211 | `93dae5aa7e94bc4c86f12b57f5fffa87fdb36537ef2e0432271401cbb5c76749` |

Os arquivos ficam fora do checkout, em `.worktrees/`, e não entram no commit.

**O que não foi executado**

O Compose de instalação definitivo, com o registry real e a promoção, continua
sendo da Fase 2 e da Fase 5: este ensaio usou uma cópia de ensaio e um
registry descartável com identidade de teste. A verificação de saúde no
loopback do host pelas portas canônicas, a sessão WebUI autenticada e a
remoção autorizada do Percival vivo ficaram pendentes neste ensaio e foram
executadas depois, no
[ensaio da WebUI](#fase-1--ativação-do-compose-e-webui-pelas-portas-canônicas--2026-12-11).
Push, tag ou publicação continuam pendentes: o `origin/main` do produto
continua em `9fe3ceb6` e nada foi enviado a nenhum remoto.

### Fase 1 — Ativação do Compose e WebUI pelas portas canônicas — 2026-12-11

**Ferramenta e escopo**

O ensaio é o [script novo do produto](../../scripts/percival-webui-smoke.py),
com o [fixture sintético de provedor](../../scripts/percival-webui-provider-fixture.py)
ao lado. O script reusa o gerador de Compose do
[ensaio de instalação](../../scripts/percival-install-smoke.py), sem duplicar a
receita: a única alteração no gerador é o parâmetro `engine_bind`, que separa
o bind de publicação dentro do Engine do bind de host. O smoke do produto
(`tests/webui/test_gateway_webui_smoke.py`) não foi alterado e é o padrão
seguido no percurso WebSocket.

O alvo é a imagem preservada, não um rebuild: o script confere o SHA-256 do
tar `151ef6b40682dad5f73c0f0a9aae3b4861aa97a7786a0dd38d236f6fcd4ffaa2` e
carrega esse tar no Engine descartável, onde reproduziu o image ID
`sha256:f2a8fcc674ad…`. O Engine é um Docker Server 27.5.1 isolado, em
container `docker:27.5.1-dind` fixado por digest, com o HOME de ensaio
montado no mesmo caminho dentro e fora do container. O HOME de ensaio é
descartável e o contexto Docker global não foi tocado.

Antes do ensaio com as portas canônicas, o mesmo script rodou de ponta a
ponta no fixture de sondagem, com a publicação do host remapeada para portas
não canônicas, para que a recusa e a remoção fossem exercitadas só depois
que o percurso estivesse validado. Esse ensaio não tocou o Percival vivo: o
`/health` respondeu 200 durante e depois dele.

**Recusa por porta ocupada, antes da remoção**

Com o Percival vivo ocupando `127.0.0.1:18790` e `127.0.0.1:8765`, a
ativação foi tentada e recusada, sem mutação: o daemon respondeu `bind for
127.0.0.1:8765 failed: port is already allocated`. O `/health` do Percival
vivo continuou respondendo 200, nenhum container do fixture ficou para trás
e nenhuma entrada durável do estado sumiu. A recusa foi observada no mesmo
caminho de ativação que o ensaio usa depois.

**Remoção autorizada da instância viva**

A remoção foi registrada antes de ocorrer: os oito containers da instância
foram inventariados com nome, imagem, id e status — `nanobot-nanobot-gateway-1`
e `nanobot-percival-mcp-broker-1`, do projeto Compose `nanobot`, mais os seis
`positronic-mcp-*` gerenciados pelo broker. O broker e o gateway foram
parados com `docker stop --time 60`, com código 0 nos dois, e os oito
containers foram removidos.

O estado foi preservado: o inventário de `~/.percival` e `~/.nanobot` tinha
1090 entradas antes da remoção e 1089 depois. A única entrada ausente é
`.percival/run/gateway.json`, que o próprio gateway apaga no encerramento
gracioso, e nenhuma entrada durável — `auth`, `config.json`, `sessions`,
`mcp-docker`, `webui`, `cli-apps`, `cron`, `history`, `media` — se perdeu.
Restaurar a instância é decisão separada do operador e não foi feito.

**Ativação e alcance pelas portas canônicas**

O mecanismo de alcance é provisório e fica na fronteira do fixture: o
`--publish` do [percival-disposable-env.sh](../../scripts/percival-disposable-env.sh)
publica as portas do Engine no loopback do host, e o Compose de ensaio publica
no Engine a partir de todas as interfaces, porque o Engine descartável não é
o host. A garantia de loopback ficou no host: `ss` mostrou `127.0.0.1:18790`
e `127.0.0.1:8765` como únicos listeners, e o Compose de distribuição não
foi alterado. O mecanismo definitivo continua sendo escolha da Fase 2.

O Compose de ensaio é a mesma cópia de ensaio do ensaio de instalação: gateway
e CLI com a mesma referência de imagem, `platform: linux/amd64`, um único bind
de estado em `/home/nanobot/.percival` em formato longo com
`create_host_path: false`, usuário `1000:1000`, `init: true`, raiz somente
leitura, tmpfs, `no-new-privileges`, `cap_drop: ALL`, `mem_limit 2048m`,
`memswap_limit 2560m`, parada graciosa de 60 s, healthcheck no `/health` e
CLI em perfil explícito, sem portas, healthcheck ou restart. O contrato
renderizado foi conferido antes de qualquer `up`.

**Percurso da WebUI**

- `/health` na porta canônica do host respondeu 200 com `{"status": "ok",
  "process": "alive", "ready": true, "websocket": "running"}` **sem
  qualquer configuração de provedor**: o core sobe, o canal WebSocket fica em
  `running` e a página é servida (8827 bytes) com o modelo padrão, ainda não
  configurado;
- `/auth/login` aceitou a senha do verificador gravado no estado descartável
  pelo próprio código da imagem e devolveu o cookie `percival_session`;
- `/webui/bootstrap`, com esse cookie, devolveu `token`, `api_token`,
  `ws_url` (`ws://127.0.0.1:8765/`), `model_name` e `terminal`;
- a WebSocket autenticada respondeu `ready` para `client_id=webui-rehearsal`,
  e `new_chat` produziu `attached` com `chat_id` e `session_updated`: a
  sessão descartável foi aberta pela interface;
- o turno que precisa de resposta foi atendido por um fixture sintético: um
  container descartável no Engine, na rede do Compose, com o alias
  `provider`, servindo o contrato `chat.completion.chunk` com uma resposta
  fixa. A configuração aponta para `http://provider:8080/v1`, com o modelo
  `custom/smoke-model`. O gateway registrou o turno como concluído, com
  `provider=custom`, e a WebUI recebeu `message_accepted`,
  `turn_model_updated`, `delta` com `synthetic-provider-answer`, `stream_end`
  e `turn_end`;
- depois de `compose restart`, o `/health` voltou a 200 e um novo login foi
  necessário, porque as sessões de login vivem em memória: a sessão
  `websocket:c62c2175-…` continuou registrada em `/api/sessions`, e a
  leitura de `/api/sessions/<chave codificada>/webui-thread` devolveu a
  pergunta e a resposta sintética, com o estado persistido no bind de estado.

**Assets empacotados**

A página e os assets servidos são os que a imagem embute: o SHA-256 do
`index.html` servido é
`7b38fe4f59891ced278795775e66cc8cafa505dc812283995701fee9a9b9aafe`, igual ao
de `/app/nanobot/web/dist/index.html` dentro do container em execução. O
`asset-manifest.json` e os três assets de entrada da página
(`assets/index-ByFVOm7h.js`, `assets/react-vendor-CenIYebu.js`,
`assets/clipboard-C_SoI3kI.js`) também conferem byte a byte. Não é um build de
desenvolvimento.

**Arquivos de evidência**

| Arquivo | Bytes | SHA-256 |
|---|---|---|
| `.worktrees/webui-jaksqqdg/results.json` | 16811 | `63d3831e0b3a263013a046430ee97e702ce25fb8f5c4b94b2e7516290acde6f9` |
| `.worktrees/webui-jaksqqdg/compose.yml` | 1639 | `17148b34f8632ff386334076432d5a646c9ce3d6db77d5a40db9eda3f45fc1f5` |
| `.worktrees/webui-jaksqqdg/compose.rendered.json` | 2672 | `8f09c9a590e8ada1b5c97a24f3908a659c2e57d44806817c66df8d4f059acaff` |
| `.worktrees/webui-jaksqqdg/run.log` | 1300 | `7b4608d2970ed7465296884c788987e1aeb695353e14ee0c978a59ad6552166b` |

Os arquivos ficam fora do checkout, em `.worktrees/`, e não entram no commit.

**O que não foi executado**

A ativação do Compose definitivo, entregue pela entrada Linux com o bundle e
o registry reais, continua sendo da Fase 2 e da Fase 5: este ensaio ativou a
cópia de ensaio da receita de instalação, pelo mesmo gerador do ensaio
anterior. O pull por digest do registry descartável não foi repetido: a
evidência do
[ensaio de instalação](#fase-1--ensaio-de-instalação-no-engine-descartável--2026-12-11),
com o mesmo tar preservado e o mesmo image ID, é reaproveitada por identidade
do artefato. O mecanismo de publicação no host do Compose de distribuição
continua aberto para a Fase 2. A restauração da instância viva não foi feita,
por ser decisão separada do operador. Push, tag e publicação continuam
pendentes: o `origin/main` do produto continua em `9fe3ceb6` e nada foi
enviado a nenhum remoto.

### Decisões do operador sobre os pontos em aberto — 2026-12-11

Bill decidiu em 11/12 sobre os seis pontos que o ensaio da WebUI deixou em
aberto. As decisões valem para o que está registrado aqui:

1. **Restaurar a instância viva no fim da execução do plano, não agora.** As
   Fases 2 e 3 ainda precisam das portas canônicas do host; o estado em
   `~/.percival` e `~/.nanobot` segue preservado e a restauração da instância
   é a última etapa da campanha.
2. **O Compose de distribuição mantém a publicação no loopback do host** —
   `127.0.0.1:18790` e `127.0.0.1:8765` — e o `--publish` do fixture fica
   restrito ao ensaio. Nada muda no Compose de distribuição; a Fase 2
   implementa a entrada Linux sobre essa base e registra no runbook da IaC
   que o caminho de ensaio tem uma camada extra de publicação.
3. **Corrigir agora o defeito de porta inválida.** A correção, os testes e o
   efeito sobre a candidata estão no
   [registro](#fase-1--correção-do-defeito-de-porta-inválida--2026-12-11).
4. **Push dos commits locais para `main`.** `main` é publicado com a conta
   dona; a CI do repositório, parada desde 11/11, volta a rodar.
5. **As credenciais da Fase 5 seguem a sequência de tasks do plano.** Docker
   Hub, token de API da conta dona, ambiente protegido, permissões de Actions
   e o repositório do bundle em SHA-256 continuam sendo ações do operador, na
   ordem do plano.
6. **Reaproveitar a evidência do pull por digest** do
   [ensaio de instalação](#fase-1--ensaio-de-instalação-no-engine-descartável--2026-12-11).
   O pull não foi repetido no ensaio da WebUI; com a candidata reconstruída, o
   ensaio de instalação roda de novo e cobre o pull com a identidade do
   artefato novo.

### Fase 1 — Correção do defeito de porta inválida — 2026-12-11

**Causa raiz**

O defeito observado no ensaio de instalação vinha de duas camadas: a porta do
listener nunca era validada, e a sonda de prontidão da WebUI assumia uma URL
sempre parseável. Com `channels.websocket.port` fora da faixa, o
`urlparse(...).port` levanta `ValueError` em `_webui_endpoint_reachable`
(`nanobot/cli/webui_support.py:446`), dentro do caminho de inicialização, e o
gateway encerrava com a exceção não tratada (`ValueError: Port out of range
0-65535`).

**Correção**

- as sondas de alcance não levantam mais: `_webui_endpoint_reachable` responde
  "não alcançável" para uma URL com porta inutilizável, e
  `_tcp_endpoint_reachable` trata o `OverflowError` de uma porta fora da faixa;
- a faixa vira contrato de configuração: `GatewayConfig.port`, `ApiConfig.port`
  e `WebSocketConfig.port` aceitam de 0 a 65535, e o `--port` da CLI do
  gateway recusa valores fora da faixa;
- o desfecho é o contrato já documentado do produto: com o listener WebSocket
  indisponível, o gateway continua vivo e o `/health` responde 503 `degraded`
  com `websocket: "failed"`, em vez de derrubar o processo.

**Testes**

Quatro testes novos, cada um com caminho alcançável, todos verificados
falhando com o código anterior e passando com o corrigido:

- `tests/cli/test_webui_support.py::test_reachability_probes_treat_an_unusable_port_as_unreachable`;
- `tests/config/test_gateway_config.py::test_listener_ports_outside_the_valid_range_are_refused`;
- `nanobot/channels/websocket/tests/test_websocket_channel.py::test_web_socket_config_port_must_be_in_the_valid_range`;
- `tests/cli/test_gateway_runtime.py::test_gateway_survives_an_out_of_range_websocket_port`.

**Candidata superada**

A correção muda os bytes do produto: a candidata `percival-gateway:0.2.0-97396de`
(image ID `sha256:f2a8fcc674ad…`, tar `151ef6b40682dad…`) **não representa mais
o `main` atual**, e toda a evidência da Fase 1 registrada até aqui — manifesto de
build, SBOM, scan de release, ensaio de instalação e ensaio da WebUI — pertence
à candidata superada. A candidata de lançamento precisa ser reconstruída a
partir do novo SHA, com a versão 0.2.1 que a triagem do scan já apontava, e a
cadeia de evidência refeita: build, SBOM, scan, ensaio de instalação e ensaio
da WebUI. O digest do manifesto publicado só existe depois da promoção da
Fase 5.

**Gates**

`ruff check .` limpo. `basedpyright nanobot` com 0 erros, executado com o
interpretador do venv de ensaio: o `.venv` do checkout está quebrado e faz o
basedpyright resolver 12 738 erros falsos, todos de tipos desconhecidos. O
`pytest` completo deu 9485 passed, 49 skipped e 13 failed; as 13 falhas são
anteriores à correção e do ambiente, não do código tocado aqui: 10 em
`tests/cli/test_session_startup.py` dependem da largura do console (com
`COLUMNS=200` as 13 passam) e 3 em `tests/cli/test_commands.py` dependem do
bundle da WebUI estar desatualizado neste checkout, o que faz o comando
`webui` tentar reconstruir a interface e falhar por falta do `bun`. As 13
falham igual em `9fe3ceb6`, o `origin/main`, e com a correção revertida.

### Fase 1 — Candidata 0.2.1 reconstruída e manifestos de build — 2026-12-11

**Por que a versão mudou**

A candidata corrigida não pode ostentar a identidade da candidata superada:
`percival-gateway:0.2.0-97396de` carrega a revisão `97396ded`, que já não
contém a correção da porta inválida. O metadado local do produto passou
portanto de 0.2.0 para 0.2.1, no commit `fc0fa461`
(`chore(release): bump the product metadata to 0.2.1`), que é a revisão
usada por todo o build registrado abaixo.

**O bump precisou de mais espelhos do que a primeira execução**

A primeira execução do bump trocou só `pyproject.toml`, a entrada do pacote
raiz no `uv.lock` e 42 cabeçalhos de metadados em `.md`. A verificação
fez o bump aparecer como incompleto: sobraram 0.2.0 em `Dockerfile`,
`Dockerfile.mcp-broker`, `docker-compose.yml`, `docker-compose.mcp-broker.yml`,
`README.md`, `docs/README.md`, `docs/agent-runtime-contract.md`,
`docs/kg-migration.md`, `docs/kg-release-notes.md`, `docs/percival-governance.md`,
`AGENTS.md`, `CONTRIBUTING.md`, `nanobot/__init__.py` e nos três scripts de
ensaio e de smoke da CI.

O achado que não é cosmético está em `nanobot/__init__.py`: o literal de
fallback de `_resolve_version()`. A imagem do broker não traz a distribuição
instalada, então `nanobot.__version__` vem desse literal; e o job Docker da
CI afirma, contra o broker, `nanobot.__version__ == '0.2.0'` e, contra o
gateway, `nanobot.__version__ == version('percival-ai') == '0.2.0'`. Sem o
literal corrigido, a candidata 0.2.1 quebraria o próprio job da CI, porque
o rótulo da imagem já responderia 0.2.1. As três asserções foram atualizadas
para 0.2.1 e foram reexecutadas contra as imagens construídas.

As duas ocorrências de 0.2.0 que restam no `main` são afirmações
históricas de 2026-12-06 e foram preservadas com a data; o movimento para
0.2.1 está datado de 2026-12-11 em `AGENTS.md` e em
`docs/percival-governance.md`.

**Candidatas construídas**

| Campo | Gateway | Broker MCP |
|---|---|---|
| Tag local | `percival-gateway:0.2.1-fc0fa46` | `percival-mcp-broker:0.2.1-fc0fa46` |
| Image ID | `sha256:1d217843753c42e877a418bf0a6515700caf9c27e0323bafaf240a530130eb99` | `sha256:871ef5ff04f48da6ede4db477a80ca36068a0c2245e3cc16c4d2555b8df726e7` |
| Plataforma | `linux/amd64` | `linux/amd64` |
| `VERSION` | `0.2.1` | `0.2.1` |
| `GIT_SHA` | `fc0fa46116cf42dac48de0349a3cd8c0d0b7354f` | o mesmo |
| Dockerfile | `Dockerfile` | `Dockerfile.mcp-broker` |
| Bases | quatro `FROM` fixados por digest | uma base fixada por digest |
| Locks | 16 (uv, WebUI e canais) | 2 (uv e requisitos do broker) |
| Contexto | 22,24 MB (transferência do BuildKit) | 11,84 kB |

O build saiu de uma worktree exclusiva e limpa (`.worktrees/fc0fa46`, SHA
`fc0fa461`), nunca da árvore de trabalho, com
`python3 scripts/percival-docker-build.py gateway mcp-broker`. O script leu
`project.version`, tomou `git rev-parse HEAD` como revisão, recusou a árvore
suja e a tag existente, fixou as bases por digest, construiu em `linux/amd64`
e validou os rótulos OCI. O registro ficou em `.worktrees/build-fc0fa46.json`
(SHA-256 `eff46e850…`), fora do checkout, e a worktree permaneceu limpa
durante e depois do build.

**Auditoria do contexto de build**

`scripts/check_docker_context.py --budget-bytes 41943040` (exit 0) gravou
`.worktrees/ctx-fc0fa46/core-context.json` (SHA-256 `985ba6de…`): revisão
`fc0fa461…`, diff de origem vazio, 1209 arquivos, 22 173 082 bytes de
conteúdo exportado (SHA-256 `adfb9743…`), 19 canários sintéticos e **zero
canário vazado**, dentro do orçamento de 41 943 040 bytes.

**Manifestos de metadados**

`scripts/write_docker_ci_manifest.py`, com os mesmos argumentos do job
Docker da CI, aceitou as duas imagens (exit 0):

| Manifesto | SHA-256 | Conteúdo |
|---|---|---|
| `.worktrees/manifest-fc0fa46/gateway-build-manifest.json` | `7fbf628c…` | `source_sha` `fc0fa461…`, image ID `sha256:1d217843…`, `linux/amd64`, versão `0.2.1`, quatro bases fixadas, locks `uv.lock` `fa1d04c0…`, `channel-locks` `8c70128d…` e `webui/package-lock.json` `f0e59130…` |
| `.worktrees/manifest-fc0fa46/broker-build-manifest.json` | `6aeebff0…` | `source_sha` `fc0fa461…`, image ID `sha256:871ef5ff…`, `linux/amd64`, versão `0.2.1`, uma base fixada, lock `docker/mcp-broker-requirements.lock` `3e32e69b…` |

O `repo_digests` que os dois manifestos carregam é o digest local da imagem,
não o de um manifesto publicado: a promoção da Fase 5 é que produz o digest
de registry.

**Verificações independentes nas imagens**

`docker image inspect` confirma, nas duas imagens, `linux/amd64`,
`org.opencontainers.image.version=0.2.1`,
`org.opencontainers.image.revision=fc0fa46116cf42dac48de0349a3cd8c0d0b7354f`,
`source` e `documentation` apontando para `p-bean-labs/percival`, licença `MIT`
e vendor `Positronic Bean Labs`. Dentro do gateway, `nanobot --version`
responde `v0.2.1`, igual ao rótulo e ao `project.version`; as duas asserções
de versão do job da CI passam contra as duas imagens; e a correção da porta
inválida está dentro do artefato: `GatewayConfig`, `ApiConfig` e
`WebSocketConfig` recusam a porta 70000 e `_tcp_endpoint_reachable(70000)`
devolve `False` em vez de levantar `ValueError`.

**Gates no SHA da candidata**

`ruff check .` limpo e `basedpyright nanobot` com 0 erros, este último
executado com o interpretador do venv de ensaio, porque o `.venv` do checkout
está quebrado e produz 12 738 erros falsos. O `pytest` completo deu 9485
passed, 49 skipped e 13 failed: são as mesmas 13 falhas ambientais já
registradas, nenhuma nova. As 10 de `tests/cli/test_session_startup.py`
dependem da largura do console e passam com `COLUMNS=200` (13 passed no
arquivo inteiro); as 3 de `tests/cli/test_commands.py` dependem do bundle da
WebUI, porque o shim `bun` do mise responde `No version is set for shim:
bun` e o comando `webui` tenta reconstruir a interface.

**Higiene da sequência de build**

A primeira construção saiu de um commit que foi reescrito depois, quando os
espelhos que faltavam entraram no mesmo commit de bump. As duas imagens
órfãs (`percival-gateway:0.2.1-4e81408` e
`percival-mcp-broker:0.2.1-4e81408`) e a worktree correspondente foram
removidas do daemon e do git, para que não exista candidata sem revisão
correspondente. Só as imagens do SHA `fc0fa461` permanecem.

**O que não foi executado**

Esta entrada cobre a reconstrução e os manifestos. O SBOM CycloneDX, o scan
de release, o artefato transportável (`docker image save`/`load`), o ensaio de
instalação e o ensaio da WebUI foram executados depois, nas entradas
[SBOM e scan de release](#fase-1--sbom-e-scan-de-release-da-candidata-021--2026-12-11)
e
[ensaios de instalação e da WebUI](#fase-1--ensaios-de-instalação-e-da-webui-na-candidata-021--2026-12-11).
Push, tag e publicação continuam pendentes: nada foi enviado a nenhum remoto
e nenhum digest de registry existe. A candidata superada `0.2.0-97396de` e seu
tar seguem no daemon e em `.worktrees/artifact-97396de/`, como já registrado.

### Fase 1 — Ensaios de instalação e da WebUI na candidata 0.2.1 — 2026-12-11

**Artefato preservado**

| Campo | Valor |
|---|---|
| Caminho | `.worktrees/artifact-fc0fa46/percival-gateway-0.2.1-fc0fa46.tar` |
| SHA-256 do arquivo | `08c27c23866a9a461c488834d8143b780d47e9cd102b1f892cb74d8d502eb0b9` |
| Tamanho | 260386816 bytes |
| Formato | OCI image layout, produzido por `docker image save` |
| Origem | `percival-gateway:0.2.1-fc0fa46`, o SHA `fc0fa461…` |

**As quatro identidades, separadas**

| Identidade | Valor | Onde |
|---|---|---|
| SHA-256 do arquivo | `08c27c23866a9a461c488834d8143b780d47e9cd102b1f892cb74d8d502eb0b9` | o tar, byte a byte |
| Image ID no host | `sha256:1d217843753c42e877a418bf0a6515700caf9c27e0323bafaf240a530130eb99` | Engine 29.10.1, store `containerd`: digest do índice OCI |
| Digest da configuração | `sha256:5c7c6ecaf1ebcfa9cbcfa1384321be5f428b9e1802d1f8fb2702261977f2c032` | Engine 27.5.1, store `overlay2`: o image ID da candidata carregada |
| Digest do manifesto | `sha256:cd1807958ab6b4944b6d965e3747cb49aa3f7d38c2a156a669ea92dd2cab0cbf` | registry descartável do ensaio, `manifest.v2+json`, não índice |

O valor comparável entre engines é o digest da configuração: a carga do tar e
o pull por digest devolveram os dois `sha256:5c7c6eca…`. O digest do manifesto
pertence ao registry descartável do ensaio, não a um registry publicado: o
digest de publicação só existe depois da promoção da Fase 5.

**Ensaio de instalação no Engine descartável**

O [ensaio de instalação](../../scripts/percival-install-smoke.py) rodou com o
tar preservado e passou nos 15 checks: Engine `27.5.1` isolado e rootful;
candidata carregada do tar e conferida por rótulo (`version 0.2.1`,
`revision fc0fa461…`); registry descartável `registry:2.8.3` no loopback do
Engine, com identidade de teste `127.0.0.1:5000/percival-rehearsal/percival-gateway`
e tag `0.2.1`; Compose de ensaio com a referência
`…:0.2.1@sha256:cd180795…`; contrato da receita conferido antes da ativação
(um bind de estado, imagem por digest, usuário não root, raiz somente
leitura, portas no loopback, sem socket Docker); estado ausente faz a
ativação falhar em vez de ser criado pelo daemon; pull por digest reproduz o
image ID `sha256:5c7c6eca…`; gateway rodando como `1000:1000` com
`/health` respondendo `{"status": "ok", "process": "alive", "ready": true,
"websocket": "running"}`; herança de root reproduzida e metadados/canais
instalados offline; erro de propriedade e falha de `setpriv` saindo com 1;
perfil `cli` rodando como serviço pontual não root sobre o mesmo bind de
estado; `/health` respondendo **503 degraded** com `websocket: "failed"`
quando o listener exigido está indisponível e voltando a 200 quando ele pode
 binds de novo; parada graciosa com saída 0 e sem SIGKILL em 0,685 s.

**Ensaio da WebUI, sem o Percival vivo**

O [ensaio da WebUI](../../scripts/percival-webui-smoke.py) precisou de uma
adaptação, porque a instância viva foi removida pelo operador em 11/12 e
fica removida até o fim do plano. A recusa por porta ocupada passa a ser
exercitada contra um listener descartável que o próprio ensaio possui e
liberra nas mesmas portas canônicas — um `PortHolder` que abre e escuta
`127.0.0.1:18790` e `127.0.0.1:8765` — e a remoção da instância viva vira
um registro de "não se aplica", com o motivo, sem tocar em container algum.
A recusa observada é a mesma da rodada anterior, no mesmo caminho de ativação:
`failed to bind host port 127.0.0.1:8765/tcp: address already in use`.

Os 18 checks passaram: HOME de ensaio fora do HOME real e do estado vivo;
inventário da instância viva vazio; recusa sem mutar o estado do operador e
sem entrada durável perdida; ambiente descartável ativo antes da primeira
escrita (HOME, `DOCKER_HOST` e Engine 27.5.1 conferidos); fixture publicado
no loopback do host, com `127.0.0.1:18790` e `127.0.0.1:8765` como únicos
listeners; candidata preservada carregada no Engine descartável; Compose
renderizado pelo gerador do produto e contrato conferido antes da ativação;
verificador de acesso gravado pelo próprio código da imagem, modo `0600`;
**`/health` respondendo 200 com `{"status": "ok", "process": "alive",
"ready": true, "websocket": "running"}` sem qualquer configuração de
provedor**, com a página servida em 8827 bytes; sessão descartável aberta
pela interface (WebSocket `ready` → `attached` + `session_updated`);
fixture sintético de provedor no Engine, na rede do Compose, com o alias
`provider`; turno respondido por ele (`delta` com `synthetic-provider-answer`,
`stream_end`, `turn_end`); releitura da sessão depois de `compose restart`,
com novo login porque as sessões de login vivem em memória; e página e
assets servidos idênticos aos empacotados na imagem — o SHA-256 do
`index.html` é `7b38fe4f59891ced278795775e66cc8cafa505dc812283995701fee9a9b9aafe`,
o mesmo da candidata anterior, e os três assets de entrada conferem
byte a byte.

**Estado do operador**

O inventário de `~/.percival` e `~/.nanobot` tinha 1089 entradas antes do
ensaio e 1089 depois, nenhuma durável perdida, e as duas árvores seguem
intactas. As portas canônicas foram liberadas ao fim e nenhum container do
ensaio ficou para trás no daemon do host.

**Arquivos de evidência**

| Arquivo | Bytes | SHA-256 |
|---|---|---|
| `.worktrees/artifact-fc0fa46/percival-gateway-0.2.1-fc0fa46.tar` | 260386816 | `08c27c23866a9a46…` |
| `.worktrees/artifact-fc0fa46/install/results.json` | 3903 | `2bf649019bd7202d…` |
| `.worktrees/artifact-fc0fa46/install/run.log` | 1221 | `0f4d71530a1f8055…` |
| `.worktrees/artifact-fc0fa46/install/install-compose.yml` | 1759 | `53aaad1f6ccfc76a…` |
| `.worktrees/artifact-fc0fa46/install/install-compose.rendered.json` | 2712 | `7be9e0e605d5af26…` |
| `.worktrees/artifact-fc0fa46/webui/results.json` | 5911 | `d1768f4f2b761d81…` |
| `.worktrees/artifact-fc0fa46/webui/run.log` | 1308 | `0061b10ef660abd6…` |
| `.worktrees/artifact-fc0fa46/webui/compose.yml` | 1639 | `56690a12f7c4832b…` |
| `.worktrees/artifact-fc0fa46/webui/compose.rendered.json` | 2672 | `b7d8ccb217a2c503…` |

Os arquivos ficam fora do checkout, em `.worktrees/`, e não entram no commit.

**O que não foi executado**

O SBOM CycloneDX e o scan de release desta candidata foram executados depois,
no [registro](#fase-1--sbom-e-scan-de-release-da-candidata-021--2026-12-11).
Nada foi enviado a nenhum remoto: não houve push de imagem, tag nem
publicação, e o digest de manifesto publicado não existe. A restauração da
instância viva continua sendo decisão do operador e não foi feita.

### Fase 1 — SBOM e scan de release da candidata 0.2.1 — 2026-12-11

**SBOM CycloneDX**

Os dois SBOMs foram gerados do artefato preservado, não do daemon, com
`syft` `anchore/syft@sha256:f65bc0bbd4821ec80e7127ce0eea3861833c29ab38cfe844e5c7adbe5ac7c404`
(linux/amd64), em container com `--network none`, lendo
`docker-archive:/scan/artifact.tar`. O job Docker da CI produz os dois
artefatos — `gateway-sbom.cdx.json` e `broker-sbom.cdx.json` — e os dois
foram refeitos aqui para a candidata 0.2.1.

| SBOM | Bytes | SHA-256 | Serial | Componentes |
|---|---|---|---|---|
| `.worktrees/artifact-fc0fa46/gateway-sbom.cdx.json` | 2044519 | `da0cd68edae4f805…` | `urn:uuid:f588996c-e438-4a98-ad00-d5d1e0265444` | 5125: 255 `library`, 4868 `file`, 1 `application`, 1 `operating-system` |
| `.worktrees/artifact-fc0fa46/broker-sbom.cdx.json` | 966825 | `7e274a9dc1208f41…` | `urn:uuid:9b46266e-b668-4144-92f9-4e2b0835b2a5` | 2761: 95 `library`, 2664 `file`, 1 `application`, 1 `operating-system` |

Os dois são CycloneDX 1.6 gerados pelo Syft 1.24.0, e os rótulos OCI
carregados em `metadata.properties` confirmam a identidade da candidata: no
gateway, `org.opencontainers.image.version=0.2.1` e
`org.opencontainers.image.revision=fc0fa46116cf42dac48de0349a3cd8c0d0b7354f`,
com `source` e `documentation` apontando para `p-bean-labs/percival`, licença
`MIT` e vendor `Positronic Bean Labs`; no broker, os mesmos valores de
versão e revisão, com a descrição própria do broker.

**Scanner, base e alvo**

O scan de release usou o Trivy 0.77.0 nativo (`/usr/bin/trivy`), o scanner
padrão escolhido em R-11, em modo `--offline-scan` e com `--input` para o
arquivo preservado:

```
trivy image --input .worktrees/artifact-fc0fa46/percival-gateway-0.2.1-fc0fa46.tar \
  --offline-scan --scanners vuln,secret,misconfig --format json
```

A base de vulnerabilidades foi atualizada antes do scan
(`trivy image --download-db-only`, exit 0): o metadado permaneceu
inalterado, o que mostra que a base local já era a mais recente publicada —
versão 2, `UpdatedAt 2026-12-11T19:05:46.652929043Z`, próxima atualização
`2026-12-12T19:05:46.652928652Z`, baixada em `2026-12-11T20:49:01Z` de
`mirror.gcr.io/aquasec/trivy-db:2`. O bundle de checks de misconfiguration
é a versão major 2, digest
`sha256:b591e9190cff4aa4e385b1a25bccfd9ecf178d3c77fd194e1410b7ce7e1df058`,
baixado em `2026-12-11T17:49:20Z`.

Nenhum scan desta cadeia recebeu socket do Docker: a candidata foi lida do
tar preservado e a base fixada também, de um tar próprio
(`.worktrees/artifact-fc0fa46/scan/base-debian-trixie-slim.tar`, SHA-256
`2c78f25b08966f7f…`), e não do daemon. A base fixada é a mesma da
candidata: `debian:trixie-slim@sha256:f6b08b09a057…`. O próprio relatório
identifica a imagem lida e o SO, Debian 13.7, e registra a distribuição do
produto instalada: `percival-ai 0.2.1`.

**Resultado**

644 registros de vulnerabilidade: 609 no alvo `debian` e 35 em `python-pkg`,
com 398 identificadores distintos. Nenhum segredo e nenhuma misconfiguration,
o Trivy não detectou arquivo de configuração na imagem. As licenças somam
1056 registros (943 do SO, 113 de Python).

O campo `Status` do Trivy precisa de leitura cuidadosa: para o alvo Debian,
`affected` e `fix_deferred` significam que a distribuição não publicou
correção, e `fixed` significa que existe uma versão corrigida — que a imagem
pode não conter. Por isso a triagem comparou a versão instalada com a versão
corrigida de cada achado, com comparação de versões Debian:

| Situação | Registros Debian | Registros Python |
|---|---|---|
| Sem correção publicada (`affected`, `fix_deferred`) | 359 | 0 |
| Versão instalada anterior à correção | 163 | 35 |
| Corrigido na versão instalada | 87 | 0 |

A exposição somada é de 557 registros (1 CRITICAL, 138 HIGH, 192 MEDIUM,
193 LOW, 33 UNKNOWN); os outros 87 já estão corrigidos na versão instalada.

**Herança da base e exposição introduzida pelo build**

A base fixada foi escaneada com a mesma base de vulnerabilidades: 261
achados, contra 609 da candidata. Duzentos e sessenta e um registros da
candidata são herdados da base com a mesma versão instalada; 348 não têm
correspondência na base, porque o build instala 43 pacotes que a base não tem
— o Trivy contou 121 pacotes na candidata e 78 na base, entre eles `git`,
`bubblewrap`, `libmagic1t64`, a pilha krb5, a pilha curl, o Perl e o
`openssh-client` compilado localmente.

O único CRITICAL exposto é `CVE-2026-60002` em `openssh-client
1:10.6p1-1+local1`, o cliente OpenSSH compilado do upstream 10.6p1 no build:
o advisory é do upstream e não há correção publicada. Os outros três CRITICAL
do `openssh-client` (`CVE-2016-1908`, `CVE-2023-28531`, `CVE-2023-38408`)
têm correção anterior à versão instalada e não são exposição. O VEX aprovado
em E21 é PURL-scoped e limitado a outros image IDs; ele não se transfere
para `sha256:5c7c6ecaf1eb…`.

As 35 dependências Python do produto vêm do `uv.lock`: `filelock 4.2.4`
(correção em 4.2.12 e 4.3.0), `lxml_html_clean 0.4.5` (0.4.7) e `soupsieve
2.10` (3.0.2 e 4.0.0), com 2 HIGH (`CVE-2026-126190`, `CVE-2026-126191`), 8
MEDIUM e 25 LOW. Atualizar esses pinos é mudança de lock, fora do escopo do
scan.

**A distribuição do produto e o matcher do scanner**

O advisory de `CVE-2026-49138` continua na base do Trivy de 11/12 sob o nome
da distribuição `nanobot-ai`, e a base não tem entrada para `percival-ai`: a
candidata instala `percival_ai-0.2.1.dist-info`, então o scanner não reporta
nada para a distribuição do próprio produto. Por E10, a versão corrigida desse
advisory é `0.2.1`, e a candidata está agora em `0.2.1`; o fix upstream
`545294c` ("fix(web): keep safe fetch preflight streaming") é ancestral de
`fc0fa461`. Isto continua a ser efeito do matcher por nome de distribuição,
não prova de que o achado sumiu: a disposição é do owner, e a triagem
documentada não é waiver.

**A exposição é a mesma da candidata superada**

A triagem da candidata 0.2.1 produz um CSV byte a byte idêntico ao da
candidata superada (`7849e8697afa87c1…`, 134922 bytes): a exposição é
inalterada, porque a base fixada e os locks são os mesmos e a correção do
defeito de porta inválida não toca dependência nem base. O script de
triagem foi validado reexecutando-o sobre os dados publicados da candidata
superada, e o resultado reproduz o CSV publicado byte a byte: a classificação
é a mesma, e não uma reinterpretação.

**Política aplicada**

D-4 (2026-11-30) mantém a CI atual com SBOM: não há severidade que reprove
o build e não há lista de exceções nesta etapa. R-11 mantém o Trivy como
scanner padrão, com todas as severidades e a base registrada, e diz que o
scan não aprova VEX, release ou promoção. A-008 exige que CVEs herdados da
imagem base sigam a postura por herança, sem alterar metadata para ocultar
achado e sem reaproveitar waiver de outra imagem.

**Arquivos de evidência**

| Arquivo | Bytes | SHA-256 |
|---|---|---|
| `.worktrees/artifact-fc0fa46/gateway-sbom.cdx.json` | 2044519 | `da0cd68edae4f805…` |
| `.worktrees/artifact-fc0fa46/broker-sbom.cdx.json` | 966825 | `7e274a9dc1208f41…` |
| `.worktrees/artifact-fc0fa46/percival-mcp-broker-0.2.1-fc0fa46.tar` | 69527552 | `d930b54bdf18aae6…` |
| `.worktrees/artifact-fc0fa46/scan/gateway-trivy-vuln-secret-misconfig.json` | 3432162 | `1d881006a03a5405…` |
| `.worktrees/artifact-fc0fa46/scan/gateway-trivy-license.json` | 951789 | `7312b2849558a731…` |
| `.worktrees/artifact-fc0fa46/scan/base-debian-trixie-slim.tar` | 31859200 | `2c78f25b08966f7f…` |
| `.worktrees/artifact-fc0fa46/scan/base-debian-trixie-slim-trivy-vuln.json` | 1357426 | `fef43b9e95283268…` |
| `.worktrees/artifact-fc0fa46/scan/triage-findings.csv` | 134922 | `7849e8697afa87c1…` |
| `.worktrees/artifact-fc0fa46/scan/triage-summary.json` | 3221 | `87c4c56575e00054…` |
| `.worktrees/artifact-fc0fa46/scan/summary-extra.json` | 3146 | `213801b68bb1b58c…` |

Os arquivos ficam fora do checkout, em `.worktrees/`, e não entram no commit.

**O que não foi executado**

O scan de release cobriu a imagem do gateway, que é a candidata promovível; a
imagem do broker recebeu SBOM, mas não foi escaneada. Não houve assinatura
nem atestação — o `cosign` não está instalado no host —, push, tag nem
publicação: nada foi enviado a nenhum remoto e o digest de manifesto
publicado não existe. Não há run remoto da CI neste SHA, porque a CI do
produto não roda desde 11/11. A disposição do owner sobre os achados sem
correção publicada, sobre o advisory da distribuição do produto e sobre os
pinos Python continua pendente, e a restauração da instância viva continua
sendo decisão do operador.

### Fase 1 — Prova do novo bind do gateway na candidata 0.2.1 — 2026-12-11

**O que a prova fecha**

O Plano 09 trocou o diretório de estado da instância de
`/home/nanobot/.nanobot` para `/home/nanobot/.percival` e deixou a validação
da imagem pendente no gate dele. Esta prova fecha essa parte com a candidata
de lançamento, `percival-gateway:0.2.1-fc0fa46`, no SHA `fc0fa461`, sobre o
mesmo tar preservado que o [scan de release](#fase-1--sbom-e-scan-de-release-da-candidata-021--2026-12-11)
e o [ensaio de instalação](#fase-1--ensaios-de-instalação-e-da-webui-na-candidata-021--2026-12-11)
cobriram: `08c27c23866a9a46…`.

**A ferramenta**

O [script novo do produto](../../scripts/percival-bind-proof.py) herda a
maquinaria do [ensaio de instalação](../../scripts/percival-install-smoke.py) —
mesmo Engine descartável 27.5.1, mesmo registry descartável, mesmo recipe de
instalação da Fase 2 — e acrescenta só a prova do bind. A imagem entra pelo
tar preservado e sai da receita fixada por digest (`sha256:cd180795…`,
config `sha256:5c7c6eca…`). O recipe renderizado é byte a byte o do ensaio de
instalação (SHA-256 `53aaad1f…`), porque é a mesma geração de Compose.

**Os bytes da candidata**

A imagem carregada responde pelo próprio código, sem rebuild:

| Constante lida na imagem | Valor |
|---|---|
| `nanobot.product.STATE_DIR_NAME` | `.percival` |
| `nanobot.product.CONTAINER_STATE_DIR` | `/home/nanobot/.percival` |
| `nanobot.product.IMAGE_ACCOUNT_HOME` | `/home/nanobot` |

O caminho antigo não aparece: `/home/nanobot/.nanobot` não existe na imagem, o
módulo do produto não contém esse literal, e o `entrypoint.sh` usa
`$HOME/.percival`, nunca `$HOME/.nanobot`.

**O gateway em execução**

Com o container no ar, o próprio processo responde onde está o estado:
`Path.home()` é `/home/nanobot`, `nanobot.product.state_dir()` é
`/home/nanobot/.percival` e `get_config_path()` é
`/home/nanobot/.percival/config.json`. O caminho antigo não existe no
container.

O bind é único: o container tem uma só montagem, o bind de estado em
`/home/nanobot/.percival`, com a origem no diretório de estado do ensaio,
raiz somente leitura, usuário `1000:1000` e nenhum socket do Docker. O
`/health` respondeu `{"status": "ok", "process": "alive", "ready": true,
"websocket": "running"}` e a parada graciosa saiu com código 0, sem SIGKILL.

O estado criado pelo processo chegou ao host por esse bind: o diretório de
estado do ensaio recebeu `cron/`, `run/` com `gateway.json`, `sessions/`,
`webui/` e `workspace/`. Nenhuma árvore legada apareceu ao lado — o
diretório `.nanobot` do home do ensaio não existe.

O `.nanobot` que aparece dentro de `workspace/` é o estado de workspace de um
projeto, que o Plano 09 preserva com o nome antigo por decisão, e não o
diretório de instância.

**Os checks**

Onze checks, todos aprovados: Engine `27.5.1` isolado e rootful; tar
preservado carregado e conferido por rótulo; registry descartável no loopback
do Engine; candidata publicada sob identidade de teste e fixada por digest;
Compose de instalação renderizado com a referência por digest; contrato da
receita (um bind de estado, imagem por digest, não root, raiz somente
leitura, portas no loopback); bytes da candidata resolvendo o estado para
`/home/nanobot/.percival`; gateway rodando sem socket do Docker e com um só
bind; gateway em execução resolvendo o próprio config para
`/home/nanobot/.percival/config.json`; estado da instância chegando ao bind
sem árvore legada ao lado; parada graciosa com saída 0 e sem SIGKILL.

**Arquivos de evidência**

| Arquivo | Bytes | SHA-256 |
|---|---|---|
| `.worktrees/artifact-fc0fa46/bind/results.json` | 4453 | `06ac5bbee46e9203…` |
| `.worktrees/artifact-fc0fa46/bind/compose.yml` | 1759 | `53aaad1f6ccfc76a…` |
| `.worktrees/artifact-fc0fa46/bind/compose.rendered.json` | 2706 | `57157d50342d72e3…` |

Os arquivos ficam fora do checkout, em `.worktrees/`, e não entram no commit.

**O que não foi executado**

O subensaio do perfil com broker — a chamada MCP pelo gestor — não foi
executado aqui e segue no
[Plano 04 da IaC](../../../positronic-bean-IaC/docs/plans/04-percival-mcp-agentico.md).
O bundle do core contém gateway e CLI: o perfil `cli` do ensaio de instalação
já rodou como serviço pontual não root sobre o mesmo bind de estado. Nada foi
enviado a nenhum remoto: não houve push de imagem, tag nem publicação.
