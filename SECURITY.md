# Security policy

Percival is the product in this private tree. The command and the Python import stay `nanobot`. The default state directory is `~/.percival` (in a container, `/home/nanobot/.percival`). Local metadata is `percival-ai` 0.2.0 and is not a published release. On 2026-12-06 that default replaced the 2026-12-03 refusal of the name. Automatic copy of an existing `~/.nanobot` tree stays forbidden. Previous data remains there until an explicit operator migration. A report about this tree goes to Positronic Bean Labs, not to the HKUDS/nanobot maintainers.

## Reporting a vulnerability

If you discover a security vulnerability in this tree:

1. Do not open a public issue, and do not file the report in HKUDS/nanobot.
2. Email Bill Kopp at `bill.kopp.dev@gmail.com`.
3. Include a description, the steps to reproduce, the potential impact, and a suggested fix when you have one.

GitHub issues are disabled on `bill-kopp-ai-dev/nanobot`. Email is the reporting channel for this tree.

## Security Best Practices

### 1. API Key Management

**CRITICAL**: Never commit API keys to version control.

```bash
# ✅ Best: Use environment variable references in config (never writes the key to disk)
# In ~/.percival/config.json:
#   "apiKey": "${ANTHROPIC_API_KEY}"
# Then supply the key at runtime via env var or Docker secret.

# ✅ Good: Store in config file with restricted permissions
chmod 600 ~/.percival/config.json

# ❌ Bad: Hardcoding keys in code or committing them
```

**Recommendations:**
- **Prefer environment variable references** (`${VAR}`) in config — the config file stores the `${VAR}` placeholder, and the plaintext value only exists in memory at runtime. See [Configuration](docs/configure/configuration.md) for the fields this checkout uses.
- When plaintext keys are stored in `~/.percival/config.json`, set file permissions to `0600` (`chmod 600`)
- Consider using an OS keyring/credential manager for production deployments
- Rotate API keys regularly
- Use separate API keys for development and production

### 2. Channel Access Control

**IMPORTANT**: Always configure `allowFrom` lists for production use.

```json
{
  "channels": {
    "telegram": {
      "enabled": true,
      "token": "YOUR_BOT_TOKEN",
      "allowFrom": ["123456789", "987654321"]
    },
    "whatsapp": {
      "enabled": true,
      "allowFrom": ["1234567890"]
    }
  }
}
```

**Security notes:**

- Prefer pairing for direct messages: omit `allowFrom`. An unapproved sender receives a pairing code. Approve that code before treating the sender as allowed.
- `allowFrom: ["*"]` allows anyone who can reach the channel and bypasses pairing.
- A listed sender is allowed. A sender who is neither listed nor already approved is refused. In a direct message, that refusal is a pairing code.
- Get your Telegram user ID from `@userinfobot`
- Use WhatsApp sender IDs as full phone numbers with country code and no leading `+`
- Review access logs regularly for unauthorized access attempts

### 3. Shell Command Execution

The `exec` tool can execute shell commands. While dangerous command patterns are blocked, you should:

- ✅ **Enable the exec sandbox** (`"tools.exec.sandbox": "bwrap"` on Linux, `"seatbelt"` on macOS) for kernel-level isolation
- ✅ Review all tool usage in agent logs
- ✅ Understand what commands the agent is running
- ✅ Use a dedicated user account with limited privileges
- ✅ Never run the `nanobot` process as root
- ❌ Don't disable security checks
- ❌ Don't run on systems with sensitive data without careful review

**Exec sandbox.** Percival's supported platform is Linux. Set the sandbox to `bwrap` there. The seatbelt backend remains in the inherited code.

Set `"tools.exec.sandbox"` to wrap every shell command in an OS sandbox. Both backends restrict filesystem access:

- Workspace directory → **read-write** (agent works normally)
- Media directory → **read-only** (can read uploaded attachments)
- System directories (`/usr`, `/bin`, `/lib`) → **read-only** (commands still work)
- The workspace's parent, which holds `~/.percival/config.json` in the default layout → **denied**, except for explicitly exposed roots
- Unlisted paths, including `~/.ssh` in the default layout → **denied**

| Backend | Value | Platform | Requires |
|---------|-------|----------|----------|
| [bubblewrap](https://github.com/containers/bubblewrap) | `"bwrap"` | Linux | `bwrap` (`apt install bubblewrap`). The `Dockerfile` in this repository installs it. There is no published Percival image yet. |
| Seatbelt | `"seatbelt"` | macOS | `sandbox-exec(1)`, shipped with macOS. |

**Windows has no backend**: nanobot logs a warning and runs the command unsandboxed.

The backends protect the workspace's parent differently. `bwrap` masks it with a tmpfs and re-exposes the workspace and allowed binds. Seatbelt has no mount namespace: it denies the parent, re-allows traversal metadata, and exposes the workspace and allowed roots. Keep configuration and credentials outside the workspace and extra binds; choosing an overly broad workspace or explicitly exposing secret-bearing paths defeats that separation.

Seatbelt does **not** expose the host's shared `/tmp`, `/var/folders`, `/Library`, or `/etc` trees. It allows system code, device reads and selected system configuration/certificate paths. `HOME` and `TMPDIR` point to the workspace. Tools must use that scratch location; on macOS use an explicit template such as `mktemp "$TMPDIR/job.XXXXXX"`, since bare `mktemp` may prefer the host's system temp directory. Tools that require other installations or caches need narrow `sandboxRoBinds` / `sandboxRwBinds`. Read-only binds revoke workspace writes beneath them; explicit read-write binds take precedence, matching bwrap's operator-controlled policy. Seatbelt also prevents renaming or removing ancestor directories of media and read-only roots, so moving a writable parent cannot bypass a read-only rule; unrelated children of those ancestors remain writable where otherwise allowed. An explicit read-write bind covering an entire read-only root overrides that root's protection, but a writable descendant does not unlock its ancestors. This is filesystem containment, not a VM or separate user identity.

Neither backend restricts network access.

Enabling the sandbox also automatically activates `restrictToWorkspace` for file tools.

**Blocked patterns:**
- `rm -rf /` - Root filesystem deletion
- Fork bombs
- Filesystem formatting (`mkfs.*`)
- Raw disk writes
- Other destructive operations

### 4. File System Access

File operations have path traversal protection, but:

- ✅ Enable `restrictToWorkspace` or the bwrap sandbox to confine file access
- ✅ Run nanobot with a dedicated user account
- ✅ Use filesystem permissions to protect sensitive directories
- ✅ Regularly audit file operations in logs
- ❌ Don't give unrestricted access to sensitive files

### 5. Network Security

**API Calls:**
- All external API calls use HTTPS by default
- Timeouts are configured to prevent hanging requests
- The OpenAI-compatible API server must set `api.api_key` when binding to `0.0.0.0` or `::`; otherwise startup fails to prevent unauthenticated network access
- Consider using a firewall to restrict outbound connections if needed

**WhatsApp:**
- Keep the neonize session database under `~/.percival/whatsapp-auth` secure (mode 0700).
- Use `nanobot channels login whatsapp --force` to remove and recreate the local session database when rotating linked devices.

### 6. Dependency Security

**Critical**: Keep dependencies updated!

```bash
# Check for vulnerable dependencies in this checkout
pip install pip-audit
pip-audit
```

Update Percival by updating this checkout and reinstalling it. `pip install --upgrade nanobot-ai` installs the upstream HKUDS package from PyPI. That package is not a Percival release.

**Important notes:**

- Run `pip-audit` regularly after enabling the channels used in production; their manifest-declared dependencies are installed into the same environment
- Review security fixes in this tree and in its dependencies. Report a finding in this tree to `bill.kopp.dev@gmail.com`

### 7. Production Deployment

For production use:

1. **Isolate the environment**

   Run the gateway from this checkout, or from an image built from this tree's Docker files. Do not treat a PyPI install of `nanobot-ai` as Percival.

2. **Use a Dedicated User**
   ```bash
   sudo useradd -m -s /bin/bash nanobot
   sudo -u nanobot nanobot gateway
   ```

3. **Set Proper Permissions**
   ```bash
   chmod 700 ~/.percival
   chmod 600 ~/.percival/config.json
   chmod 700 ~/.percival/whatsapp-auth
   ```

4. **Enable logging**

   The default gateway log is `~/.percival/logs/gateway.log`. Read it with `nanobot gateway logs`.

5. **Use Rate Limiting**
   - Configure rate limits on your API providers
   - Monitor usage for anomalies
   - Set spending limits on LLM APIs

6. **Regular updates**

   Update this checkout and review its dependency locks. A newer HKUDS/nanobot release on PyPI is not automatically an update for Percival. Intake of upstream fixes follows [RUNBOOK-sync-upstream.md](RUNBOOK-sync-upstream.md).

### 8. Development vs Production

**Development:**
- Use separate API keys
- Test with non-sensitive data
- Enable verbose logging
- Use a test Telegram bot

**Production:**
- Use dedicated API keys with spending limits
- Restrict file system access
- Enable audit logging
- Regular security reviews
- Monitor for unusual activity

### 9. Data Privacy

- **Logs may contain sensitive information** - secure log files appropriately
- **LLM providers see your prompts** - review their privacy policies
- **Chat history is stored locally** - protect the `~/.percival` directory. An unmigrated `~/.nanobot` tree still holds previous data until an explicit operator migration; protect that tree as well
- **API keys are in plain text** - use OS keyring for production

### 10. Incident Response

If you suspect a security breach:

1. **Immediately revoke compromised API keys**
2. **Review logs for unauthorized access**
   ```bash
   nanobot gateway logs
   ```

   The same text is in `~/.percival/logs/gateway.log` for the default gateway.
3. **Check for unexpected file modifications**
4. **Rotate all credentials**
5. **Update this checkout** and reinstall the editable package
6. **Report the incident** to `bill.kopp.dev@gmail.com`

## Security Features

### Built-in Security Controls

✅ **Input Validation**
- Path traversal protection on file operations
- Dangerous command pattern detection
- Input length limits on HTTP requests

✅ **Authentication**
- Channel access is the allow list plus pairing approval. `allowFrom: ["*"]` allows every sender and bypasses pairing
- Failed authentication attempt logging

✅ **Resource Protection**
- Command execution timeouts (60s default)
- Output truncation (10KB limit)
- HTTP request timeouts (10-30s)

✅ **Secure Communication**
- HTTPS for all external API calls
- TLS for Telegram API
- WhatsApp session secrets stay in the local session database

## Known Limitations

⚠️ **Current Security Limitations:**

1. **No Rate Limiting** - Users can send unlimited messages (add your own if needed)
2. **Plain Text Config** - API keys stored in plain text in `config.json` (prefer `${VAR}` env references when possible, or use keyring for production)
3. **No Session Management** - No automatic session expiry
4. **Limited Command Filtering** - Only blocks obvious dangerous patterns (enable the bwrap sandbox for kernel-level isolation on Linux)
5. **No Audit Trail** - Limited security event logging (enhance as needed)

## Security checklist

Before deploying Percival:

- [ ] API keys stored securely (not in code)
- [ ] Config file permissions set to 0600
- [ ] `allowFrom` lists configured for all channels
- [ ] Running as non-root user
- [ ] Exec sandbox enabled (`"tools.exec.sandbox": "bwrap"`) on Linux deployments
- [ ] File system permissions properly restricted
- [ ] Dependencies updated to latest secure versions
- [ ] Logs monitored for security events
- [ ] Rate limits configured on API providers
- [ ] Backup and disaster recovery plan in place
- [ ] Security review of custom skills/tools

## Updates

**Last updated:** 2026-12-03

Security reports for this tree go to `bill.kopp.dev@gmail.com`. HKUDS/nanobot publishes its own advisories and release notes for the upstream project. Those pages do not describe Percival.

## License

See [LICENSE](LICENSE).
