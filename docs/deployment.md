# Deployment

For Percival's verified mode/UID/state/probe boundaries, read the
[Agent Runtime Contract](agent-runtime-contract.md). The I2 report file is no
longer in this checkout; section 5 of that contract keeps the historical baseline
and the 2026-12 review of the current tree. Stage-2 still defers VPS deployment
and real-data cutover. The recipes below are inherited operating notes, not a
Percival production rollout.
Compose gateway + broker is canonical; API is an alternative opt-in runtime (`api`
profile). Do not start another gateway/API/service writer on the same instance state.
The Render entrypoint was exercised locally; this is not a Render deployment certification.

Use this page after `nanobot agent -m "Hello!"` works locally. Deployment keeps long-running surfaces online: WebUI, chat apps, heartbeat, Dream, cron jobs, and channel connections.

## Before You Deploy

Check these once before Render, Docker, systemd, or LaunchAgent:

| Check | Why it matters |
|---|---|
| `nanobot status` shows the expected config and workspace | Confirms the process will read the instance you meant to run |
| `nanobot agent -m "Hello!"` works | Proves install, config, provider, model, and workspace writes before adding a service layer |
| Secrets are in environment variables or protected config files | API keys, bot tokens, OAuth state, and chat credentials should not be world-readable |
| The active config directory (including `sessions/`) and workspace are persistent | Sessions follow `--config`; memory, generated artifacts, and the workspace identity marker follow the workspace |
| Channel access control is intentional | Use `allowFrom`, pairing, run `nanobot auth init` to set the instance password, or private test channels before exposing the bot |
| Ports are planned | Gateway health defaults to local-only `127.0.0.1:18790`; WebUI/WebSocket defaults to `8765`; `nanobot serve` defaults to `8900` |
| Logs are easy to reach | Use `docker compose logs`, `journalctl`, LaunchAgent log files, or `nanobot gateway --verbose` while diagnosing startup |

Restart the deployed process after editing `config.json`. Long-running processes read config at startup.

## Choose a Runtime

| Runtime | Use it for | State location | Useful first command |
|---|---|---|---|
| Render | One-click hosted gateway and WebUI | Persistent disk at `/home/nanobot/.nanobot` | [Deploy to Render](#render) |
| Docker Compose | Repeatable container runs on Linux servers or workstations | Bind-mount `~/.nanobot` to `/home/nanobot/.nanobot` | `docker compose run --rm nanobot-cli agent -m "Hello!"` |
| Docker CLI | Manual container testing or small one-off hosts | Bind-mount `~/.nanobot` to `/home/nanobot/.nanobot` | `docker run -v ~/.nanobot:/home/nanobot/.nanobot --rm nanobot status` |
| systemd user service | Linux user-level gateway that restarts automatically | Host user's `~/.nanobot` unless you pass explicit paths | `systemctl --user status nanobot-gateway` |
| macOS LaunchAgent | macOS gateway that starts after login | Host user's `~/.nanobot` unless the plist passes explicit paths | `launchctl list \| grep ai.nanobot.gateway` |

## Render

Run nanobot online without managing a server. The blueprint deploys the gateway and bundled WebUI together, with a persistent disk so sessions, memory, and chat history survive restarts.

> [!IMPORTANT]
> This setup requires a paid Render service because persistent disks are not available on the free tier. During setup, provide `ANTHROPIC_API_KEY` and run `nanobot auth init` to set the single instance password; the gateway will then accept browser logins on the public WebUI.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/HKUDS/nanobot)

[Review the deployment blueprint](../render.yaml)

### First Deployment

1. Click **Deploy to Render**, sign in, and review the Blueprint. It creates one Starter web service and a 1 GB persistent disk.
2. Enter your `ANTHROPIC_API_KEY`. Run `nanobot auth init` on the deployed instance to set the instance password; save that password in your password manager, since it is what you type into the public WebUI login form.
3. Create the Blueprint and wait for the service status to become **Live**. The first build can take several minutes.
4. Open the generated `onrender.com` URL. The **Authentication required** page means the gateway is running: enter the same instance password to open the WebUI.

The model API key is used by nanobot to call Anthropic. The instance password only protects access to this deployment; do not share it in issues, screenshots, or chat.

### Updates and Data

The Blueprint disables automatic deploys so upstream repository changes do not unexpectedly restart your agent. To update, open the service in the Render Dashboard and choose **Manual Deploy → Deploy latest commit**.

The persistent disk keeps `config.json`, sessions, memory, WebUI history, cron state, media, and logs across restarts and updates. The deployment initializes `config.json` only when it does not already exist, so settings changed later in the WebUI are not replaced on every boot.

If deployment fails, open the service **Logs** page first. A missing model key fails provider requests after startup, while an unset or rotated instance password leaves you on the authentication page.

## Docker

> [!TIP]
> The `-v ~/.nanobot:/home/nanobot/.nanobot` flag mounts your local config directory into the container, so your config and workspace persist across container restarts.
> The container runs as the non-root user `nanobot` (UID 1000) and reads config from `/home/nanobot/.nanobot`. Always mount your host config directory to `/home/nanobot/.nanobot`, not `/root/.nanobot`.
> If you get **Permission denied**, fix ownership on the host first: `sudo chown -R 1000:1000 ~/.nanobot`, or pass `--user $(id -u):$(id -g)` to match your host UID. Podman users can use `--userns=keep-id` instead.
>
> [!IMPORTANT]
> Official Docker usage currently means building from this repository with the included `Dockerfile`. Docker Hub images under third-party namespaces are not maintained or verified by HKUDS/nanobot; do not mount API keys or bot tokens into them unless you trust the publisher.

> [!IMPORTANT]
> The gateway and WebSocket channel default to `host: "127.0.0.1"` in config. Docker `-p` cannot reach container loopback. Compose sets `PERCIVAL_DOCKER_GATEWAY_HOST=0.0.0.0` for both listeners at runtime, while publishing to host loopback. For plain Docker without that override, configure both binds explicitly:
>
> ```json
> {
>   "gateway": { "host": "0.0.0.0" },
>   "channels": {
>     "websocket": {
>       "host": "0.0.0.0",
>       "port": 8765
>     }
>   }
> }
> ```
>
> Before the first start, `cd` to the directory containing this `docker-compose.yml` and run `docker compose run --rm nanobot-cli auth init` to set the single instance password; the gateway will then start normally on `0.0.0.0`. See [`webui.md#lan-access`](./webui.md#lan-access) for browser login details.
> The gateway health route itself is intentionally minimal and unauthenticated. When the
> container binds it to `0.0.0.0`, publish port `18790` to host loopback only; place any
> remotely monitored health endpoint behind a firewall or reverse proxy. If another host
> must probe it directly, replace `127.0.0.1` in the port mapping with a trusted host
> interface and restrict inbound traffic to the monitoring system.

### Cloudflare Tunnel + Cloudflare Access

For a local `cloudflared` process in front of nanobot, Cloudflare Access can
provide an outer access-control layer, but it does not replace Percival's
instance-password login. Forward the login, bootstrap, and WebSocket requests
to the same gateway listener; preserve matching `Host` and `Origin`, and pass
`X-Forwarded-Proto: https` only from a trusted proxy peer so the gateway can
mark session cookies `Secure`. `trustedProxyAuth` assertions do not bypass the
instance session or WebSocket token checks. Keep the origin gateway restricted
to the tunnel/proxy and localhost.

### Docker Compose

The default image preinstalls WhatsApp dependencies. To bake other enabled
channels into an image (required for immutable/offline deployments), pass
a comma-separated `NANOBOT_CHANNELS` build argument:

```bash
NANOBOT_CHANNELS=whatsapp,telegram,slack docker compose build
```

The build installs the selected channel locks together with hashes and verifies
dependency compatibility. It never falls back to unpinned manifest resolution.
The list replaces the default `whatsapp`; include every channel you intend to use.

F3 Docker candidates set `NANOBOT_RUNTIME_PACKAGE_INSTALL=0`: missing dependencies
produce an actionable startup error, or a WebUI 409 before configuration changes.
Rebuild with `NANOBOT_CHANNELS` or `NANOBOT_EXTRAS`, validate and deploy the new image.
Preinstalled channels can still be enabled. Native Python optional installation is
unchanged. Setting the variable explicitly to `1` is a mutable development opt-in;
the fixed dependency-set claim no longer applies. This application policy does not
make the venv a security boundary: UID 1000 still owns it, while an alternate UID
only has read access. Bake dependencies for either UID and for offline operation.

The Compose file pins the container user to the host user that owns the
persistent `~/.nanobot` volume, so the bind-mounted state is writable end-to-
end without the root entrypoint having to traverse a 0700 directory it cannot
read. The defaults match the in-image user (UID/GID 1000); if the host user
has a different UID/GID, export them before `docker compose up`:

```bash
NANOBOT_UID=$(id -u) NANOBOT_GID=$(id -g) docker compose up -d
```

When the override is missing or the values are wrong, the container refuses
to start with an actionable error and the fix is the same export above.
The main image's `entrypoint.sh` retains the root+privilege-drop path for
plain Docker and Render's root-owned disk. The broker is a separate image,
fixed to UID 65532, and does not run that entrypoint.

```bash
# Run these from the directory containing docker-compose.yml.
install -d -m 0700 "$HOME/.config/percival"
docker compose run --rm nanobot-cli onboard               # first-time setup
docker compose run --rm nanobot-cli auth init            # set the instance password
vim ~/.nanobot/config.json                                # add API keys
docker compose up -d nanobot-gateway                      # start gateway
```

Compose publishes the WebUI and gateway ports on host loopback by default. The
gateway listens on its container interface for Docker forwarding. WebUI
authentication is backed by the verifier at `~/.nanobot/auth/verifier.json`,
created by `nanobot auth init`; the gateway no longer reads
`PERCIVAL_DOCKER_GATEWAY_TOKEN_ISSUE_SECRET_FILE`. Without a verifier, the
sign-in page can listen, but protected bootstrap and WebSocket access reject
unauthenticated requests. Keep `.env` private and reuse the same instance
password across restarts.

```bash
docker compose run --rm nanobot-cli agent -m "Hello!"   # run CLI
docker compose logs -f nanobot-gateway                   # view logs
docker compose down                                      # stop
```

The default Compose file drops all Linux capabilities except `CHOWN`, `SETUID`,
`SETGID` and `KILL`: the first three support root bootstrap, and `KILL` allows a
root init to forward signals after the child becomes UID 1000. The agent child
retains no effective capabilities. It also enables `no-new-privileges`, so the non-root process cannot regain those
bootstrap capabilities through setuid binaries or file capabilities. Docker's default
AppArmor/seccomp profiles remain enabled. If you explicitly set
`"tools.exec.sandbox": "bwrap"` in `~/.nanobot/config.json`, add the bwrap
override file when starting containers:

```bash
docker compose -f docker-compose.yml -f docker-compose.bwrap.yml up -d nanobot-gateway
docker compose -f docker-compose.yml -f docker-compose.bwrap.yml run --rm nanobot-cli agent -m "Hello!"
```

The override adds `CAP_SYS_ADMIN` and disables AppArmor/seccomp confinement for the
container so bubblewrap can create its nested namespaces. It preserves
`no-new-privileges`. The host must also allow unprivileged user namespaces; the
override cannot bypass a host-level namespace restriction. Use it only when the
bwrap sandbox is enabled.

### Docker

```bash
# Build the image
docker build -t nanobot .

# Or preinstall a regular Python extra such as Bedrock support
docker build --build-arg NANOBOT_EXTRAS=bedrock -t nanobot .

# Or preinstall dependencies for a specific set of channels
docker build --build-arg NANOBOT_CHANNELS=telegram,slack -t nanobot .

# Initialize config (first time only)
docker run -v ~/.nanobot:/home/nanobot/.nanobot --rm nanobot onboard

# Edit config on host to add API keys
vim ~/.nanobot/config.json

# Run gateway (connects to enabled channels, e.g. Telegram/Discord/Mochat).
# `-p 8765:8765` exposes the WebSocket channel / WebUI alongside the gateway
# health endpoint on 18790.
docker run \
  --cap-drop ALL \
  --cap-add CHOWN --cap-add SETGID --cap-add SETUID \
  --security-opt no-new-privileges:true \
  -v ~/.nanobot:/home/nanobot/.nanobot \
  -p 18790:18790 -p 8765:8765 \
  nanobot gateway

# If `tools.exec.sandbox: "bwrap"` is enabled, run with the extra permissions
# bubblewrap needs for nested namespaces. Without them, `bwrap` may exit with
# `clone3: Operation not permitted`.
docker run \
  --cap-drop ALL \
  --cap-add CHOWN --cap-add SETGID --cap-add SETUID --cap-add SYS_ADMIN \
  --security-opt no-new-privileges:true \
  --security-opt apparmor=unconfined \
  --security-opt seccomp=unconfined \
  -v ~/.nanobot:/home/nanobot/.nanobot \
  -p 127.0.0.1:18790:18790 -p 8765:8765 \
  nanobot gateway

# Or run a single command
docker run -v ~/.nanobot:/home/nanobot/.nanobot --rm nanobot agent -m "Hello!"
docker run -v ~/.nanobot:/home/nanobot/.nanobot --rm nanobot status
```

## Linux Service

Run the gateway as a systemd user service so it starts automatically and restarts on failure.

Preview the generated unit first:

```bash
nanobot gateway install-service --manager systemd --dry-run
```

Install, enable, and start it:

```bash
nanobot gateway install-service --manager systemd
```

For a custom instance, pass the same config/workspace selector you use to run the gateway:

```bash
nanobot gateway install-service \
  --manager systemd \
  --name nanobot-telegram \
  --config ~/.nanobot-telegram/config.json \
  --workspace ~/.nanobot-telegram/workspace
```

Common operations:

```bash
systemctl --user status nanobot-gateway        # check status
systemctl --user restart nanobot-gateway       # restart after config changes
journalctl --user -u nanobot-gateway -f        # follow logs
nanobot gateway uninstall-service --manager systemd
```

The installer writes `~/.config/systemd/user/nanobot-gateway.service`, runs
`systemctl --user daemon-reload`, enables the unit, and restarts it. It uses the
current Python executable with `python -m nanobot gateway --foreground`, so the
service runs in the same environment you used to install nanobot.

> **Note:** User services only run while you are logged in. To keep the gateway running after logout, enable lingering:
>
> ```bash
> loginctl enable-linger $USER
> ```

## macOS LaunchAgent

Use a LaunchAgent when you want `nanobot gateway` to stay online after you log in, without keeping a terminal open.

Preview the generated plist first:

```bash
nanobot gateway install-service --manager launchd --dry-run
```

Install, load, enable, and start it:

```bash
nanobot gateway install-service --manager launchd
```

For a custom instance:

```bash
nanobot gateway install-service \
  --manager launchd \
  --name nanobot-telegram \
  --config ~/.nanobot-telegram/config.json \
  --workspace ~/.nanobot-telegram/workspace
```

Common operations:

```bash
launchctl list | grep ai.nanobot.gateway
launchctl kickstart -k gui/$(id -u)/ai.nanobot.gateway
nanobot gateway uninstall-service --manager launchd
```

The installer writes `~/Library/LaunchAgents/ai.nanobot.gateway.plist`, uses the
current Python executable with `python -m nanobot gateway --foreground`, and
writes LaunchAgent logs under `~/.nanobot/logs/`.

> **Note:** if startup fails with "address already in use", stop the manually started `nanobot gateway` process first.
