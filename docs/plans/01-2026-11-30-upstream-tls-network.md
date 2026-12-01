# Percival 01 — TLS do Codex e validação de rede

**Estado:** proposto em 2026-11-30 · **Sequência:** 01 de 05 · **Base da análise:** `a78afed5`.

## Objetivo

Manter a verificação de certificados em todas as chamadas do provedor Codex e fazer o transporte de saída usar os endereços validados pelo Percival. A correção de TLS vem primeiro e pode ser integrada assim que passar pelos seus checks. A validação de rede forma uma segunda unidade de integração. Ambas usam os contratos atuais de configuração e armazenamento. [Relatório, item 1](../reports/2026-11-30-nanobot-upstream-release-review.md#1-tls-do-codex-e-validação-de-rede).

## Mudanças e execução

- [ ] **01.1 — TLS do Codex, v0.4.1.** Revisar `_ssl_context` e `_request_codex` no provedor. Retirar a segunda chamada que desabilita a verificação após erro de certificado e manter um contexto verificado também nos caminhos com proxy. Conferir os caminhos de streaming e de compactação que compartilham o envio, a apresentação do erro e a configuração de CAs confiáveis. Preservar os parâmetros de proxy e a entrega dos eventos de streaming. [Provedor local](../../nanobot/providers/openai_codex_provider.py) · [Upstream `c8dba74fc`](https://github.com/HKUDS/nanobot/commit/c8dba74fc5e334370143affb8514827a3c239866).
- [ ] **01.2 — Pinagem de DNS, v0.4.0.** Adaptar a normalização dos nomes `str` e `bytes` em `pin_resolved_url_dns` para que o transporte use a mesma resolução que a validação. Preservar a serialização de acesso ao resolvedor e sua restauração após a requisição. [Rede local](../../nanobot/security/network.py) · [Upstream `cb03b0938`](https://github.com/HKUDS/nanobot/commit/cb03b0938da667492da52c378f896b5b312198e7).
- [ ] **01.3 — Validação de host, v0.4.2.** Aplicar o filtro upstream na entrada de `resolve_url_target`, antes do DNS e onde o parser ainda não descartou caracteres da entrada original. Conferir a adaptação nos chamadores de WebFetch e MCP HTTP. Preservar a política de URLs permitidas, a revalidação dos destinos de redirecionamento, a exceção explícita de loopback e a resolução delegada ao proxy confiável quando configurada. Integrar com 01.2 após verificar os dois caminhos de saída. [WebFetch](../../nanobot/agent/tools/web.py) · [MCP HTTP](../../nanobot/agent/tools/mcp.py) · [Política local de segurança](../../.agent/security.md) · [Upstream `085521823`](https://github.com/HKUDS/nanobot/commit/085521823ea0484f72a0641473b092a4dda9a91a).

## Aceite e verificação

| Parte | Evidência exigida para integração |
| --- | --- |
| TLS | Certificado confiável funciona em conexão direta e pelos modos de proxy afetados. Um erro de validação encerra a chamada sem uma nova tentativa sem verificação. O caminho de erro mantém o diagnóstico e os testes usam credenciais de fixture. [Testes do Codex](../../tests/providers/test_openai_codex_provider.py) |
| DNS | Nomes aceitos em texto e bytes usam os endereços validados. Entradas inválidas são recusadas antes de consultar DNS. Conferir IPv4/IPv6, loopback explícito, redirecionamentos e o proxy confiável, conforme os caminhos suportados. [Testes de rede](../../tests/security/test_security_network.py) · [Testes MCP](../../tests/tools/test_mcp_tool.py) |

Rodar os testes focados e os checks Python afetados com `pytest`, `basedpyright nanobot` e `ruff check .`. Conferir a seleção de jobs do CI para o diff, inclusive o gate Docker-MCP se acionado pelo código alterado. Registrar separadamente o resultado de TLS e de rede e os SHAs Percival que ele cobre. [CI](../../.github/workflows/ci.yml).

## Integração

Usar um worktree limpo a partir do `main` vigente do Percival para cada unidade que integrar separadamente. Preferir `cherry-pick -x` quando o patch couber isolado e um patch adaptado com SHA de origem quando houver divergência. Os patches derivam do upstream sob MIT. Preservar licença e atribuição. Registrar o SHA integrado, a decisão por mudança, os conflitos de contrato e os checks no registro da integração. Esta regra vale para toda a sequência 01–05. [Licença upstream](https://github.com/HKUDS/nanobot/blob/v0.4.2/LICENSE) · [Runbook](../../RUNBOOK-sync-upstream.md) · [Governança B11–B12](../percival-governance.md#b11-selective-upstream-intake) · [Reúso de evidência](../../.agent/workflow.md).

Se uma adaptação falhar no aceite, corrigir ou manter fora da integração a unidade afetada. Uma regressão após integração admite revert do patch isolado com nova verificação dos caminhos de segurança citados. [Próximo plano, isolamento do shell e da fila WebUI](02-2026-11-30-upstream-shell-webui-isolation.md).
