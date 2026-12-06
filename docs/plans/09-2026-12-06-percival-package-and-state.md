# Percival 09 — Nome do pacote e diretório de estado

**Plano de implementação · ainda não executado.** O operador pediu, em 2026-12-06, duas mudanças no Percival 0.2.0: o nome da distribuição Python passa a `percival-ai`, e o diretório padrão de persistência do agente passa a `~/.percival`. Este arquivo é o plano. Ele não altera código, não move `/home/bill/.nanobot` e não publica nada.

A versão de lançamento continua `0.2.0`. O comando continua `nanobot`. O import Python continua `nanobot`. A conta Unix continua `nanobot`, UID 1000, com home `/home/nanobot`. O `USER` final do `Dockerfile` continua `root`: o entrypoint derruba o processo para `nanobot`, e o Compose fixa `1000:1000`. O que muda no container é o diretório de estado, de `/home/nanobot/.nanobot` para `/home/nanobot/.percival`. Esse caminho absoluto é o alvo do bind. O entrypoint continua a usar `$HOME` mais o nome do diretório; com a conta `nanobot`, isso é o mesmo caminho.

O inventário abaixo foi conferido na árvore `47bbec20` em 2026-12-06. A fase 0 ainda grava o HEAD do commit que começar a implementação, se a árvore tiver andado.

[Governança](../percival-governance.md) · [Contrato de runtime](../agent-runtime-contract.md) · [README](../../README.md).

## Decisão

| Item | Agora | Depois deste plano |
| --- | --- | --- |
| Produto | Percival | Percival |
| Distribuição Python | `nanobot-ai` | `percival-ai` |
| Versão | `0.2.0` | `0.2.0` |
| Comando | `nanobot` | `nanobot` |
| Import | `nanobot` | `nanobot` |
| Estado no host | `~/.nanobot` | `~/.percival` |
| Estado no container | `/home/nanobot/.nanobot` | `/home/nanobot/.percival` |
| Conta da imagem | `nanobot` (UID 1000) | `nanobot` (UID 1000) |
| Publicação | nenhuma | nenhuma |

O nome `percival-ai` é metadado local. Não existe pacote Percival no PyPI, e este plano não cria tag, repositório público, upload nem push de imagem. `pip install percival-ai` não é um instalador do Percival. A instalação continua sendo a deste checkout, como no README.

Em 2026-12-03 o rascunho que copiava o estado para `~/.percival` foi removido, e essa cópia automática ficou sem aprovação. Este plano substitui essa recusa só no ponto do nome padrão. A cópia automática continua proibida. A árvore viva em `/home/bill/.nanobot` só muda na fase 5, com uma ordem explícita do operador, depois do código novo estar em uso.

## Fora deste plano

- Renomear o import `nanobot`, o diretório `nanobot/`, o comando `nanobot` ou o script `nanobot-desktop-tui`.
- Renomear o usuário Unix `nanobot` da imagem, o `HOME` `/home/nanobot` ou o nome dos serviços Compose.
- Renomear o estado dentro de um workspace de projeto. Ficam como estão: `_WORKSPACE_STATE_DIR = ".nanobot"` em `nanobot/session/manager.py`, o diretório ignorado `.nanobot` em `nanobot/agent/tools/search.py` e em `nanobot/apps/cli/service.py`, e `_TOOL_RESULTS_DIR = ".nanobot/tool-results"` em `nanobot/utils/helpers.py`. A WebUI redacta `/.nanobot/tool-results/` por esse mesmo nome. São sessões e artefatos de um workspace, não o diretório de instância. Mudá-los abandonaria dados já gravados em projetos.
- Trocar o módulo `nanobot/nanobot.py` ou os exports preguiçosos `".nanobot"` em `nanobot/__init__.py`. Essa string é o módulo Python, não o diretório de estado.
- Trocar o rótulo launchd `ai.nanobot.` em `nanobot/gateway/service.py` ou a chave de extensão `dev.nanobot`.
- Tratar `allowed_x_handles: ["nanobot_ai"]` em `tests/providers/test_xai_grok_provider.py` como nome da distribuição. É um identificador de exemplo.
- Prefixos temporários `.nanobot-delete-` e `.nanobot-revoke-`. Não são o diretório de persistência.
- Publicar `percival-ai`, apontar o verificador de versão para o PyPI, ou transformar `scripts/install.sh` e os blocos herdados do quick start em instalador Percival. `scripts/install.sh` também cria `~/.nanobot/venv` e procura `~/.nanobot/config.json` porque instala a HKUDS. Esses caminhos ficam.
- Editar o repositório de IaC, mover dados reais, fazer deploy ou cutover. O contrato de host `/srv/pblabs/` continua com o dono de IaC. Não editar a árvore viva do operador em `scripts/percival_mcp_broker_f1.py`, `scripts/percival_mcp_f1_access_probe.py` e `scripts/f4-rollback-percival-test.py`: os três citam `/home/bill/.nanobot`. Não reescrever `scripts/percival-vps-inventory.sh`: ele observa `~/.nanobot`, `~/.percival` e o candidato F0 `/srv/percival/.percival`, que não é o padrão deste plano.
- Reescrever planos fechados, o handoff de 2026-10-23, auditorias e relatórios. Esses textos registram o nome e o caminho da época.

## Fase 0 — Fonte única e inventário

- [ ] **Fixar a base.** Registrar `git rev-parse HEAD` e `git status --short` no commit que começar a implementação. A versão em `pyproject.toml` é `0.2.0`. Não há release publicada.
- [ ] **Criar um único nome de distribuição no código.** Os leitores de metadado usam a string `percival-ai` vinda de um só lugar, ou leem o nome instalado sem repetir `nanobot-ai`. Os leitores de hoje são `nanobot/__init__.py` (`_pkg_version("nanobot-ai")`, com fallback no `pyproject.toml` e depois o literal `"0.2.0"`), `nanobot/optional_features.py` (`metadata("nanobot-ai")`, `requires("nanobot-ai")` e o alvo `nanobot-ai[extra]` quando não há lista de requisitos), `scripts/build_tui_wheels.py` (`metadata["Name"] != "nanobot-ai"` e o radical do wheel `nanobot_ai-`) e `scripts/percival-i2-runtime-smoke.py` (`version('nanobot-ai')`). O mesmo `__init__.py` também exporta o módulo `".nanobot"`; isso não entra neste item.
- [ ] **Criar um único diretório de estado no Python.** Um constante, por exemplo `STATE_DIR_NAME = ".percival"`, fica num módulo que `nanobot/config/loader.py` e `nanobot/config/paths.py` possam importar sem ciclo. Hoje `get_config_path()` é definido no loader (`Path.home() / ".nanobot" / "config.json"`), e `paths.get_config_path()` só delega para o loader. O constante deriva config, workspace, histórico e sessões legadas. Os outros literais do padrão, que passam a usar o mesmo nome, são `nanobot/config/schema.py` (`workspace: "~/.nanobot/workspace"`), `nanobot/gateway/runtime.py`, `nanobot/gateway/service.py` (logs do launchd em `self.home / ".nanobot" / "logs"`; continua o home do instalador, não `get_logs_dir()`), `nanobot/cli/mcp_docker_f1.py`, `nanobot/cli/remote.py`, `nanobot/webui/remote_ssh.py` (default do campo), `nanobot/webui/remote_discovery.py` (o script `_LOCATE` sintetiza `home / ".nanobot/config.json"` quando a unit não tem `--config`), `nanobot/mcp_docker/inventory.py` (um dos três candidatos; `.positronic` e `opencode` ficam) e o fallback de `nanobot/channels/qq/runtime.py` quando `get_media_dir("qq")` falha. O formulário vazio da WebUI repete o default em `webui/src/components/remote/RemoteConnectionsPage.tsx`. Mídia, logs, cron, WebUI, `auth/`, `pairing.json`, `whatsapp-auth/` e o estado Weixin já nascem do pai de `get_config_path()` (`get_data_dir` / `get_runtime_subdir`); não ganham um segundo literal. Atualizar o comentário ou a docstring que ainda descreve o padrão antigo: `nanobot/pairing/store.py`, `nanobot/nanobot.py`, `nanobot/session/manager.py` e o campo `state_dir` de `nanobot/channels/weixin/runtime.py`. Um caminho explícito de `--config`, `set_config_path` ou de perfil remoto salvo não é reescrito.
- [ ] **Alinhar o literal do container no mesmo lote.** Shell e Docker não importam o constante Python. O nome `.percival` entra, junto, no entrypoint (`dir="$HOME/.nanobot"`, que passa a `$HOME/.percival`, e a mensagem `chown ~/.nanobot`), no `Dockerfile` (`mkdir -p /home/nanobot/.nanobot`), em `render.yaml` (`mountPath: /home/nanobot/.nanobot`) e no alvo dos binds. Em `docker-compose.yml` mudam a origem `~/.nanobot`, o alvo `/home/nanobot/.nanobot`, o workspace da API `/home/nanobot/.nanobot/api-workspace` e os comentários que repetem esses caminhos. Em `docker-compose.mcp-broker.yml` a origem continua `${PERCIVAL_STATE_HOST_PATH}`; só os três alvos `/home/nanobot/.nanobot` mudam. O broker em `nanobot/mcp_docker/broker.py` aceita exatamente um mount `Type == "bind"` cujo `Destination` é `/home/nanobot/.nanobot` e cujo `Source` é `PERCIVAL_STATE_HOST_PATH`. O destino interno fica `/home/nanobot/.percival`. A origem do Compose base fica `~/.percival`. A origem do overlay do broker não vira um literal `~/.percival`.
- [ ] **Separar o que é padrão do que é fixture.** Testes que afirmam o padrão do produto mudam. Testes que só simulam um bind arbitrário, como caminhos de exemplo em `tests/mcp_docker/test_mount_policy.py`, continuam válidos se o cenário não for "o padrão do Percival". Não fazer substituição cega de toda ocorrência de `.nanobot`: ela também é o módulo `nanobot/nanobot.py`, o estado de workspace e um caminho de exemplo.

**Evidência de saída.** Uma lista fechada, no registro da fase, dos arquivos que leem o nome da distribuição e dos arquivos que criam ou exigem o diretório padrão. O constante Python e os literais de shell/Docker apontam para o mesmo nome.

## Fase 1 — Distribuição `percival-ai`

- [ ] **Trocar o nome em `pyproject.toml`.** `name = "percival-ai"`. A versão permanece `0.2.0`. O script `nanobot = "nanobot.cli.entry:main"` permanece. Não criar script `percival`.
- [ ] **Regenerar só a identidade do pacote raiz em `uv.lock`.** O pacote editável passa de `name = "nanobot-ai"` para `name = "percival-ai"`, versão `0.2.0`. Revisar o diff e recusar upgrade incidental de dependência. Não editar hashes de pacotes de terceiros à mão.
- [ ] **Ensinar o código a ler `percival-ai`.** `__version__` resolve pelo metadado de `percival-ai`, com o mesmo fallback do `pyproject.toml`. Extras e `requires` usam esse nome. A mensagem de reinstalação em `nanobot/providers/oauth_guidance.py` deixa de mandar atualizar `nanobot-ai`. Ela aponta para reinstalar este checkout pelo mesmo método, sem citar um pacote PyPI.
- [ ] **Desligar a consulta ao PyPI como se fosse o Percival.** `nanobot/webui/version_check.py` hoje lê `https://pypi.org/pypi/nanobot-ai/json` e devolve `https://pypi.org/project/nanobot-ai/`. As duas apontam para o pacote da HKUDS. Não trocar essas URLs para `percival-ai`: esse nome não está publicado, e uma resposta de outro projeto não é atualização do Percival. Enquanto não houver release publicada, o verificador não anuncia update. Os testes em `tests/webui/test_version_check.py` e `tests/webui/test_settings_routes.py` acompanham esse contrato.
- [ ] **Ajustar os leitores locais do nome.** `scripts/build_tui_wheels.py` e `tests/cli/test_tui_wheels.py` passam a esperar `Name: percival-ai` e o radical `percival_ai-` no wheel e no `dist-info`. `tests/channels/test_channel_plugins.py` espera `percival-ai[bedrock]` no alvo de instalação quando não há lista de requisitos. `tests/cli/test_commands.py`, `tests/webui/test_settings_api.py` e `tests/agent/test_onboard_logic.py` acompanham a frase nova de `oauth_guidance.py`, que não cita pacote PyPI. O smoke I2 passa a afirmar `version('percival-ai') == '0.2.0'`.
- [ ] **Não converter instaladores herdados.** `scripts/install.sh` e os blocos `uv tool install nanobot-ai` / `pip install nanobot-ai` em `docs/start/quick-start.md` instalam a HKUDS. Continuam rotulados como upstream. `nanobot/skills/update-setup/SKILL.md` deixa de oferecer `pip install nanobot-ai` como atualização do Percival; a atualização deste checkout segue o README. `docs/releasing.md` descreve o build herdado e manda não publicar o Percival com esses comandos. O radical do wheel nesse comando acompanha `scripts/build_tui_wheels.py` (`percival_ai-`). O aviso de não publicar permanece.

**Evidência de saída.** Num ambiente descartável, `python -m pip install -e .` mostra `Name: percival-ai` e `Version: 0.2.0`. `import nanobot` funciona e `nanobot.__version__` é `0.2.0`. `nanobot --version` continua sendo o comando. Nenhuma chamada restante do produto trata o PyPI `nanobot-ai` como release do Percival.

## Fase 2 — Diretório padrão `~/.percival`

- [ ] **Criar estado novo só em `~/.percival`.** Sem config explícita, `get_config_path()` é `~/.percival/config.json`. O workspace padrão é `~/.percival/workspace`. Histórico, sessões legadas, mídia, logs, auth e `mcp-docker/` nascem debaixo desse pai. O mesmo vale para o usuário do container: `/home/nanobot/.percival`.
- [ ] **Não ler nem mover `~/.nanobot` sozinho.** Se `~/.percival` não existe e `~/.nanobot` existe, o processo não copia, não renomeia e não apaga a árvore antiga. Também não abre a árvore antiga como fallback silencioso: isso manteria dois padrões. A primeira execução no código novo, antes da fase 5, cria `~/.percival` vazio se for um onboard deliberado, e a documentação diz que os dados anteriores continuam em `~/.nanobot` até a migração do operador.
- [ ] **Preservar caminho explícito.** `--config`, `set_config_path` e um `config_path` já salvo num perfil remoto continuam apontando para o arquivo pedido. O padrão novo de descoberta e de formulário é `~/.percival/config.json`. O default do formulário está em `webui/src/components/remote/RemoteConnectionsPage.tsx` e no campo de `nanobot/webui/remote_ssh.py`. Testes que afirmam esse default acompanham. Um perfil que já guardou `~/.nanobot/config.json`, inclusive fixture de perfil salvo, não é reescrito.
- [ ] **Trocar o bind e a checagem do broker no mesmo commit.** O Compose base monta `~/.percival` em `/home/nanobot/.percival` no gateway, na API e no CLI. O overlay `docker-compose.mcp-broker.yml` continua a montar `PERCIVAL_STATE_HOST_PATH` nesse mesmo alvo. O broker só aceita um bind (`Type == "bind"`) cujo destino é esse caminho e cuja origem é `PERCIVAL_STATE_HOST_PATH`. O workspace da API passa a `/home/nanobot/.percival/api-workspace`. Entrypoint, `Dockerfile`, `render.yaml` e os ensaios que montam ou leem `/home/nanobot/.nanobot` usam o caminho novo: `scripts/percival-i2-runtime-smoke.py`, `scripts/percival-f1-validate.sh`, `scripts/percival-f2-docker-smoke.sh`, `scripts/percival_mcp_f1_driver.py`, `scripts/percival-a012-shutdown-rehearsal.py`, `scripts/d11/d9_rehearsal.py`, `scripts/d11/skill_rehearsal.py`, e os drivers que rodam dentro do container com `Path.home() / ".nanobot"`: `tests/mcp_docker/a012_driver.py`, `tests/mcp_docker/smoke_driver.py` e `tests/mcp_docker/notes_profile_driver.py`. `scripts/percival-remote-ssh-regression.py` cria o config do usuário de fixture no padrão; acompanha o nome novo. `scripts/percival_mcp_broker_f0.py` é o protótipo F0, não um bind de estado: a entrada da denylist `/home/nanobot/.nanobot` passa a `/home/nanobot/.percival`. `/root/.percival` e `/host/root/.percival` ficam; não são o diretório deste plano.
- [ ] **Deixar o estado de workspace quieto.** Não mudar `_WORKSPACE_STATE_DIR`. Um projeto que já tem `./.nanobot/` continua sendo lido nesse nome.
- [ ] **Não reescrever `config.json` na leitura.** Uma config copiada ainda pode dizer `"workspace": "~/.nanobot/workspace"`. Esse campo só é ajustado na migração explícita da fase 5, e só quando o valor for exatamente o padrão antigo. Um workspace escolhido pelo operador permanece.

**Evidência de saída.** Com `HOME` descartável e sem config, onboard cria `~/.percival/config.json` e não cria `~/.nanobot`. Com as duas árvores presentes, o processo usa só `~/.percival`. Com `--config` apontando para um arquivo fora dos dois padrões, usa esse arquivo. O teste de destino do broker falha se Compose e broker divergirem.

## Fase 3 — Documentos vivos

Atualizar só páginas que descrevem o estado atual. A frase vigente passa a ser: distribuição `percival-ai` 0.2.0, comando `nanobot`, import `nanobot`, estado `~/.percival`, estado no container `/home/nanobot/.percival`. Isso não é release publicada.

- [ ] **Páginas de identidade.** `README.md` (tabela "Names in this checkout"), `CONTRIBUTING.md`, `SECURITY.md`, `docs/README.md`, `docs/percival-governance.md`, `docs/agent-runtime-contract.md`, `AGENTS.md`. Registrar que o pedido de 2026-12-06 substitui a recusa de 2026-12-03 quanto ao nome padrão, e que a cópia automática continua fora. A frase presente "o nome público do pacote segue em aberto", ou "undecided", passa a dizer que o metadado local é `percival-ai` e que isso não publica o pacote. A frase histórica do I2, que alinhou `nanobot-ai` a 0.1.0, fica. No contrato de runtime e em `AGENTS.md`, a frase que entrega a I4 o rename de `~/.nanobot` para `.percival` junto com `/srv/pblabs` se separa: este plano muda só o diretório padrão. O layout de host `/srv/pblabs` continua com IaC, e I4 não fica marcada como feita.
- [ ] **Manual que cita o caminho padrão.** `docs/start/`, `docs/use/`, `docs/configure/`, `docs/operate/`, `docs/extend/` e `SECURITY.md`, onde o exemplo é o diretório de instância ou `config.json`. Incluir `webui/README.md` e `docs/extend/python-sdk.md`.
- [ ] **Notas de candidato.** `docs/kg-release-notes.md` e `docs/kg-migration.md` passam a dizer `percival-ai` 0.2.0. Continuam rascunho sem tag. `nanobot-ai` 0.3.5 segue como distribuição herdada.
- [ ] **Manter o histórico.** `docs/iac-p0-contract-handoff.md`, `docs/plans/closed/`, os planos 01–08 e relatórios datados conservam `nanobot-ai` e `~/.nanobot` como registro do que era verdade na data. Não "corrigir" esses arquivos para `percival-ai`.
- [ ] **Manter o aviso de PyPI.** Onde uma página diz para não instalar o `nanobot-ai` da HKUDS como Percival, o aviso permanece. Some apenas a frase que apresenta `nanobot-ai` como o nome deste checkout.

**Evidência de saída.** Busca nas páginas vivas não encontra `nanobot-ai` como nome deste checkout nem `~/.nanobot` como padrão atual. As ocorrências restantes estão em registro histórico, inclusive o alinhamento I2 a `nanobot-ai` 0.1.0, em bloco upstream rotulado, no estado interno de workspace, ou no layout de host que continua com IaC.

## Fase 4 — Verificação

Usar CPython 3.12 num `UV_PROJECT_ENVIRONMENT` descartável. Não recriar o `.venv` de root do checkout. Não rodar `ruff format`.

- [ ] **Metadado.** No ambiente descartável, o nome instalado é `percival-ai` e a versão é `0.2.0`. `tests/test_package_version.py` continua lendo a versão do `pyproject.toml` num import sem metadado instalado (`python -S`). Ele não prova o nome da distribuição.
- [ ] **Caminhos.** `tests/config/test_config_paths.py`, `tests/gateway/test_runtime.py`, `tests/webui/test_remote_discovery.py` (o default sintetizado `home / ".nanobot/config.json"`), `nanobot/channels/websocket/tests/test_websocket_channel.py` (sufixo `/.nanobot/workspace`) e `tests/session/test_session_location.py` (a ausência de sessões legadas no home de teste) passam a fixar o padrão novo. O mesmo vale para os testes de CLI, QQ e do formulário remoto que fixam o padrão. Um teste novo cobre o caso "só existe `~/.nanobot`": o processo não lê nem move essa árvore. `tests/gateway/test_gateway_service.py` passa caminhos explícitos `/Users/test/.nanobot/...` como opções de arranque; isso não é o padrão e não é reescrito só por conter a string. `tests/tools/test_tool_validation.py` usa `~/.nanobot/config.json` como caminho de exemplo fora do workspace; o guard não resolve o diretório padrão.
- [ ] **Broker e Compose.** O destino esperado é `/home/nanobot/.percival`. A checagem de um único bind continua falhando fechada quando a origem não é o estado declarado.
- [ ] **Qualidade do diff.** `ruff check` nos arquivos tocados e `basedpyright` nesses módulos. `git diff --check` no patch. Suíte focada de config, CLI de versão, extras e broker. A suíte inteira, a CI remota, o SBOM e o scan não são gate deste plano.
- [ ] **Imagem, só se o lote mudar Dockerfile ou Compose.** Build local `linux/amd64` não é publicação. O rótulo `org.opencontainers.image.version` continua `0.2.0`, vindo de `ARG VERSION` nos dois Dockerfiles. O smoke I2, se for rodado, continua a montar o estado de fixture em `/fixture/state`; o alvo dentro do container passa a `/home/nanobot/.percival`. Ele não usa o `~/.nanobot` nem o `~/.percival` do operador. Não fazer push.

**Evidência de saída.** Comandos, SHA, ambiente e contagens ficam no registro da fase. Falha de teste entra no registro antes de o plano ser dado como fechado.

## Fase 5 — Migração do estado vivo

Esta fase não entra no commit de código. Ela espera uma ordem separada do operador, com o gateway parado.

Árvore de origem neste host: `/home/bill/.nanobot`. Destino: `/home/bill/.percival`. O mesmo procedimento vale para outro usuário, trocando o home.

- [ ] **Parar escritores.** Gateway, CLI de sessão, broker e qualquer container que monte o estado. Confirmar que não há processo com o diretório aberto.
- [ ] **Copiar, não mover.** `cp -a` para `~/.percival`, preservando dono, modo e symlinks. Não apagar a origem neste passo. Se `~/.percival` já existir, parar e não misturar as duas árvores.
- [ ] **Ajustar só o workspace padrão.** Se `config.json` tiver `workspace` igual a `~/.nanobot/workspace` ou ao caminho absoluto antigo, gravar `~/.percival/workspace`. Qualquer outro workspace fica como está. Gravar em modo `0600`, como o contrato já exige.
- [ ] **Conferir.** `config.json` modo `0600`. O diretório `auth/` modo `0700` e `auth/verifier.json` modo `0600`, como `nanobot/access/credential.py` grava. `whatsapp-auth/` modo `0700`, como `SECURITY.md` já pede. O token do broker continua modo `0640` no grupo aprovado, não `0700`. Subir o gateway contra `~/.percival` e ler saúde, uma sessão existente e o broker. A origem `~/.nanobot` permanece intacta até o operador pedir a remoção.
- [ ] **Compose no host.** Preparar `mkdir -p ~/.percival` com o UID dono antes de `docker compose up`. O bind não cria a pasta como root.

**Evidência de saída.** Caminhos, modo dos segredos, e a confirmação de que a origem ainda existe. Sem essa ordem, a fase 5 não roda. Rollback da cópia é continuar apontando para `~/.nanobot` com o binário anterior, ou passar `--config` explícito. Apagar a origem não faz parte do rollback.

## Encerramento

- [ ] O checkout instala como `percival-ai` 0.2.0, importa como `nanobot` e responde ao comando `nanobot`.
- [ ] Uma instalação nova persiste em `~/.percival` e, no container, em `/home/nanobot/.percival`.
- [ ] Nenhuma partida copia ou apaga `~/.nanobot`.
- [ ] Nenhuma página viva oferece PyPI `nanobot-ai` ou PyPI `percival-ai` como instalação do Percival.
- [ ] Tag, repositório público, upload e deploy continuam sem autorização.

Quando as fases 1 a 4 estiverem no commit, atualizar a frase de governança que ainda diz que o estado permanece `~/.nanobot`. A fase 5 fica aberta até a ordem de migração.
