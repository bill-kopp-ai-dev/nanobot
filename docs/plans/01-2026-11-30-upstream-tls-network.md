# Percival 01 — TLS do Codex e validação de rede

**Revisão 2 · Proposto · Sequência 01 de 05.** Base Percival `d30bc50b`. O código de runtime é o mesmo de `a78afed5`, analisado no relatório. A revisão upstream cobriu as tags v0.4.0–v0.4.2 e a ponta pública `02e04a6c` como referência para correções posteriores. [Relatório, item 1](../reports/2026-11-30-nanobot-upstream-release-review.md#1-tls-do-codex-e-validação-de-rede) · [Releases HKUDS](https://github.com/HKUDS/nanobot/releases) · [Ponta revisada](https://github.com/HKUDS/nanobot/commit/02e04a6cfd75ad305c0a0a6b72b0c90b27659bb5).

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

- [ ] Conferir `git status --short --branch` e o SHA do `main`. Preservar mudanças locais e registrar a versão de Python e as dependências do lock usadas nas verificações.
- [ ] Aplicar cada unidade no `main` privado por patch isolado com SHA de origem ou `cherry-pick -x` quando separável. Preservar licença e atribuição MIT e registrar decisões de adaptação, testes e SHAs integrados no plano que possui a mudança. B11 mantém a vedação a rebase do histórico publicado e a fast-forward a partir do HKUDS. [Licença upstream](https://github.com/HKUDS/nanobot/blob/v0.4.2/LICENSE) · [B11](../percival-governance.md#b11-selective-upstream-intake).
- [ ] Usar a mesma regra nas cinco etapas da campanha. Revisar o diff e rodar os gates locais antes de concluir cada unidade. Usar `git diff --check` para patch em andamento e `git show --check` no commit resultante, inclusive após `cherry-pick`. Quando houver push privado autorizado, conferir o CI do Percival para o SHA correspondente. Registrar checks pendentes com o motivo e reaproveitar a evidência válida. [Workflow](../../.agent/workflow.md) · [CI](../../.github/workflows/ci.yml).

## Fase 1 — Corrigir o contexto TLS do Codex

- [ ] Traçar `OpenAICodexProvider._call_codex` até `_request_codex`. O helper `_send` serve tanto à geração quanto à compactação nativa. A cache atual tem entradas separadas para contexto verificado e inseguro. Substituir pela cache de um contexto verificado com CAs do ambiente e manter a política separada de roteamento do cliente quando há proxy explícito. Preservar streaming, callbacks, refresh OAuth e o catálogo de modelos como fluxos existentes. [Provider](../../nanobot/providers/openai_codex_provider.py).
- [ ] Remover o tratamento por correspondência textual da falha de certificado que leva a `verify=False`. Confirmar que a falha chega ao diagnóstico existente com a etapa da requisição, preservando a política geral de erro ou fallback entre provedores e a proteção de credenciais.
- [ ] Ajustar os testes do provider para inspecionar contexto, opções de proxy e contagem de chamadas. Verificar conexão direta com confiança padrão, CA de fixture configurada com proxy explícito e erro de certificado sem nova transmissão insegura. Cobrir o caminho de compactação quando a falha ocorrer no envio compartilhado. [Testes do Codex](../../tests/providers/test_openai_codex_provider.py).

**Saída da fase.** A verificação permanece ativa em todos os envios Codex, inclusive com proxy explícito. O TLS pode ser commitado separadamente após os testes do provider e os checks comuns.

## Fase 2 — Corrigir a pinagem e validar antes da resolução

- [ ] Em `pin_resolved_url_dns`, fazer nomes textuais e bytes aceitos convergirem à mesma comparação, preservando ponto final, famílias IPv4 e IPv6, delegação de nomes diferentes e restauração do resolvedor após sucesso, erro ou cancelamento. Manter a serialização já usada por `PinnedDNSAsyncTransport`. [Rede](../../nanobot/security/network.py).
- [ ] Em `resolve_url_target`, validar a entrada antes que `urlparse` remova caracteres de controle. Após o parse, validar o hostname antes de chamar o resolvedor. Preservar esquema HTTP(S), nomes válidos, IPv6 entre colchetes, allowlist de rede e a exceção de loopback somente onde o chamador a habilita.
- [ ] Mapear as rotas diretas e por proxy de WebFetch e MCP HTTP/SSE. Verificar a validação da URL inicial, os pontos em que `urljoin` ou HTTPX normalizam destinos e a verificação de cada redirecionamento antes do envio. O probe MCP direto tenta o IP validado. Os mounts de proxy e `NO_PROXY` escolhem transporte diferente. Preservar a decisão existente sobre quem resolve cada rota. [WebFetch](../../nanobot/agent/tools/web.py) · [MCP HTTP/SSE](../../nanobot/agent/tools/mcp.py).
- [ ] Estender os testes existentes com resolvedor e transporte de fixture. Confirmar rejeição antes do DNS, pinagem para ambos os tipos de nome e restauração do resolvedor ao final. Usar os testes de WebFetch e MCP para confirmar destinos permitidos, bloqueio em redirecionamento, probe, configuração de proxy e `NO_PROXY`. [Rede](../../tests/security/test_security_network.py) · [WebFetch](../../tests/tools/test_web_fetch_security.py) · [MCP](../../tests/tools/test_mcp_tool.py) · [Probe MCP](../../tests/tools/test_mcp_probe.py).

**Saída da fase.** O caminho direto usa somente a resolução aprovada. Os caminhos por proxy mantêm sua política atual de validação e escolha de transporte.

## Fase 3 — Verificar e fechar o lote

- [ ] Rodar `uv run --no-sync pytest` para os arquivos focados das duas fases, `uv run --no-sync basedpyright nanobot` e `uv run --no-sync ruff check .`. Atualizar o roteiro de diagnóstico local se a orientação sobre CA ou proxy mudar.
- [ ] Conferir os filtros do CI para o diff final. Alterações em `nanobot/` ativam o gate de imagem. `nanobot/agent/tools/mcp.py` também ativa o smoke do broker em Engine 27.5.1. Registrar esses resultados no SHA que cobre os respectivos caminhos. [CI](../../.github/workflows/ci.yml).
- [ ] Registrar um resultado para TLS e outro para rede, inclusive o adiamento da mudança pós-tag de proxy. Se houver regressão, corrigir a unidade afetada com teste focado. Se precisar revertê-la, identificar a proteção que o revert remove e repetir a verificação da fronteira antes de considerar o lote encerrado.

[Próximo plano, isolamento do shell e da fila WebUI](02-2026-11-30-upstream-shell-webui-isolation.md).
