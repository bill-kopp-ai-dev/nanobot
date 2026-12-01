# Percival 01 — TLS do Codex e validação de rede

**Revisão 3 · Proposto · Sequência 01 de 05.** Base Percival `f8a3af76`. O código de runtime continua o de `a78afed5`, analisado no relatório; `d30bc50b` e `f8a3af76` só alteram documentação. A revisão upstream cobriu as tags v0.4.0–v0.4.2 e a ponta pública `02e04a6c` como referência para correções posteriores. [Relatório, item 1](../reports/2026-11-30-nanobot-upstream-release-review.md#1-tls-do-codex-e-validação-de-rede) · [Releases HKUDS](https://github.com/HKUDS/nanobot/releases) · [Ponta revisada](https://github.com/HKUDS/nanobot/commit/02e04a6cfd75ad305c0a0a6b72b0c90b27659bb5).

> **Comentário de execução.** Por decisão de Bill Kopp, fazer as atualizações desta campanha diretamente no `main` privado do Percival. O projeto ainda não foi lançado e Bill é a única pessoa trabalhando nele. [Exceção em B11](../percival-governance.md#b11-selective-upstream-intake).

## Escopo e ordem

Corrigir primeiro a verificação TLS do Codex. Em seguida, consolidar a pinagem e a validação dos caminhos HTTP. TLS e rede são unidades independentes de integração e funcionam com a configuração atual. Preservar a política de saída do Percival, inclusive a distinção entre conexão direta com pinagem e conexão por proxy. O fluxo de publicação segue B13. [Runbook](../../RUNBOOK-sync-upstream.md) · [Política de segurança](../../.agent/security.md) · [Governança de release](../percival-governance.md#b13-release-authority).

| Mudança | Origem | Ação no Percival |
| --- | --- | --- |
| TLS do Codex | [v0.4.1 · `c8dba74fc`](https://github.com/HKUDS/nanobot/commit/c8dba74fc5e334370143affb8514827a3c239866) | Adaptar o contexto verificado e remover a tentativa insegura. O `_send` local usa o caminho HTTP. |
| DNS em bytes | [v0.4.0 · `cb03b0938`](https://github.com/HKUDS/nanobot/commit/cb03b0938da667492da52c378f896b5b312198e7) | Normalizar o nome antes de comparar ao host validado. |
| Entrada de URL | [v0.4.2 · `085521823`](https://github.com/HKUDS/nanobot/commit/085521823ea0484f72a0641473b092a4dda9a91a) | Rejeitar controles antes do parser e espaços no hostname antes do DNS. |
| DNS via proxy MCP selecionado | [Pós-v0.4.2 · `9fd27fdba`](https://github.com/HKUDS/nanobot/commit/9fd27fdba64a9cd659fdfaf840b1e101d421b7b4) | Manter fora deste lote. O patch pressupõe configuração de proxy por servidor que antecede a validação no upstream. O caminho local tem decisão de proxy de ambiente e mounts `NO_PROXY`. |

## Fase 0 — Preparar a execução e o registro

- [x] Conferir `git status --short --branch` e o SHA do `main`. Preservar mudanças locais e registrar a versão de Python e as dependências do lock usadas nas verificações.
- [x] Aplicar cada unidade no `main` privado por patch isolado com SHA de origem ou `cherry-pick -x` quando separável. Preservar licença e atribuição MIT e registrar decisões de adaptação, testes e SHAs integrados no plano que possui a mudança. B11 mantém a vedação a rebase do histórico publicado e a fast-forward a partir do HKUDS. [Licença upstream](https://github.com/HKUDS/nanobot/blob/v0.4.2/LICENSE) · [B11](../percival-governance.md#b11-selective-upstream-intake).
- [x] Usar a mesma regra nas cinco etapas da campanha. Revisar o diff e rodar os gates locais antes de concluir cada unidade. Usar `git diff --check` para patch em andamento e `git show --check` no commit resultante, inclusive após `cherry-pick`. Quando houver push privado autorizado, conferir o CI do Percival para o SHA correspondente. Registrar checks pendentes com o motivo e reaproveitar a evidência válida. [Workflow](../../.agent/workflow.md) · [CI](../../.github/workflows/ci.yml).

**Registro da fase, 2026-12-01.** Nenhuma unidade de código foi aplicada nesta fase.

- `main` local e `origin/main` estão em `f8a3af766380d421eac5ec8514c741bacf34677a` (`f8a3af76`, `docs(plans): expand upstream update campaign`). A única mudança local fora deste plano é `.obsidian/workspace.json`; ela permanece fora do commit.
- Verificações deste lote usam `uv.lock` no blob `8b584fa29110` (commit `26cad20f`, SHA-256 `55d1b1c7d369c12652b034476d72f4fdf0cb17de3912c217577ff450773e6f18`), `revision = 3`, `requires-python = ">=3.11"`. O `uv` seleciona CPython 3.12.14. O `.venv` existente aponta para `/usr/local/bin/python3`, que não existe, e o diretório é de root, então a fase não recria o ambiente. O `python3` do host é 3.14.8 e não substitui o interpretador do lock.
- Cada unidade entra no `main` privado por patch isolado, com o SHA de origem no registro, ou por `cherry-pick -x` quando o commit for separável. A licença upstream é MIT. Adaptação, testes e SHA integrado ficam neste plano. Não há rebase do `main` publicado nem fast-forward a partir do HKUDS. O mesmo vale para os planos 02 a 05.
- Antes de encerrar uma unidade: revisar o diff, `git diff --check` no patch em andamento e `git show --check` no commit. Gates locais nas fases seguintes. Não houve push, então não há CI remoto deste SHA. Nenhum check fica pendente por esta fase. Evidência anterior só se reaproveita com o diff interveniente e o contrato que ela cobriu.

## Fase 1 — Corrigir o contexto TLS do Codex

- [ ] Traçar `OpenAICodexProvider._call_codex` até `_request_codex`. O helper `_send` serve tanto à geração quanto à compactação nativa e, neste checkout, só fala HTTP: não há fallback WebSocket para copiar do upstream. A cache atual tem entradas separadas para contexto verificado e inseguro, e `trust_env` do contexto segue `self.proxy is None`. Substituir por um único contexto com `verify=True` e `trust_env=True`, para que `SSL_CERT_FILE` e `SSL_CERT_DIR` valham com ou sem proxy explícito. No cliente HTTP, manter `proxy=` e `trust_env=False` quando o proxy do Codex está configurado, para a confiança da CA não alterar a rota. Preservar streaming, callbacks, refresh OAuth e o catálogo de modelos como fluxos existentes. [Provider](../../nanobot/providers/openai_codex_provider.py).
- [ ] Remover o tratamento por correspondência textual da falha de certificado que leva a `verify=False`. Confirmar que a falha chega ao diagnóstico existente com a etapa da requisição, preservando a política geral de erro ou fallback entre provedores e a proteção de credenciais.
- [ ] Ajustar os testes do provider para inspecionar contexto, opções de proxy e contagem de chamadas. Verificar conexão direta com confiança padrão, CA de fixture configurada com proxy explícito e erro de certificado sem nova transmissão insegura. Cobrir o caminho de compactação quando a falha ocorrer no envio compartilhado. [Testes do Codex](../../tests/providers/test_openai_codex_provider.py).

**Saída da fase.** A verificação permanece ativa em todos os envios Codex, inclusive com proxy explícito. O TLS pode ser commitado separadamente após os testes do provider e os checks comuns.

## Fase 2 — Corrigir a pinagem e validar antes da resolução

- [ ] Em `pin_resolved_url_dns`, fazer nomes textuais e bytes aceitos convergirem à mesma comparação, preservando ponto final, famílias IPv4 e IPv6, delegação de nomes diferentes e restauração do resolvedor após sucesso, erro ou cancelamento. Manter a serialização já usada por `PinnedDNSAsyncTransport`. [Rede](../../nanobot/security/network.py).
- [ ] Em `resolve_url_target`, validar a entrada antes que `urlparse` remova caracteres de controle. Após o parse, validar o hostname antes de chamar o resolvedor. Preservar esquema HTTP(S), nomes válidos, IPv6 entre colchetes, allowlist de rede e a exceção de loopback somente onde o chamador a habilita.
- [ ] Mapear os três egressos que já existem e preservar quem resolve cada um. No caminho direto, `PinnedDNSAsyncTransport` valida e pina o IP. Com proxy de ambiente, os mounts e `NO_PROXY` escolhem o transporte e o probe MCP direto retorna sem abrir TCP no IP pinado quando `env_proxy_applies_to_url` é verdadeiro. Com proxy explícito, WebFetch não instala o transporte pinado, e o download de imagem valida com `trust_remote_dns=True` porque o proxy faz o DNS final. A mudança em `resolve_url_target` também alcança canais, marketplace e esse download; não alterar o ramo `trust_remote_dns`. Verificar a URL inicial, os pontos em que `urljoin` ou HTTPX normalizam destinos e cada redirecionamento antes do envio. [WebFetch](../../nanobot/agent/tools/web.py) · [MCP HTTP/SSE](../../nanobot/agent/tools/mcp.py) · [Imagem](../../nanobot/providers/image_generation.py).
- [ ] Estender os testes existentes com resolvedor e transporte de fixture. Confirmar rejeição antes do DNS, pinagem para ambos os tipos de nome e restauração do resolvedor ao final. Usar os testes de WebFetch e MCP para confirmar destinos permitidos, bloqueio em redirecionamento, probe, configuração de proxy e `NO_PROXY`. [Rede](../../tests/security/test_security_network.py) · [WebFetch](../../tests/tools/test_web_fetch_security.py) · [MCP](../../tests/tools/test_mcp_tool.py) · [Probe MCP](../../tests/tools/test_mcp_probe.py).

**Saída da fase.** O caminho direto usa somente a resolução aprovada. Os caminhos por proxy mantêm sua política atual de validação e escolha de transporte.

## Fase 3 — Verificar e fechar o lote

- [ ] Rodar `uv run --no-sync pytest` para os arquivos focados das duas fases, `uv run --no-sync basedpyright nanobot` e `uv run --no-sync ruff check .`. Em [`docs/troubleshooting.md`](../troubleshooting.md), na seção do Codex, registrar que a falha de certificado não gera nova tentativa, que `SSL_CERT_FILE` e `SSL_CERT_DIR` valem para o pedido de modelo com ou sem proxy explícito e não mudam a rota, e que login OAuth e o catálogo de modelos conservam o transporte atual. Não copiar a frase upstream sobre fallback WebSocket. A página está em `docs/*` e, sozinha, não liga os gates de imagem nem de broker.
- [ ] Conferir os filtros do CI para o diff final. Alterações em `nanobot/` ativam o gate de imagem. `nanobot/agent/tools/mcp.py` também ativa o smoke do broker em Engine 27.5.1. Registrar esses resultados no SHA que cobre os respectivos caminhos. [CI](../../.github/workflows/ci.yml).
- [ ] Registrar um resultado para TLS e outro para rede, inclusive o adiamento da mudança pós-tag de proxy. Se houver regressão, corrigir a unidade afetada com teste focado. Se precisar revertê-la, identificar a proteção que o revert remove e repetir a verificação da fronteira antes de considerar o lote encerrado.

[Próximo plano, isolamento do shell e da fila WebUI](02-2026-11-30-upstream-shell-webui-isolation.md).
