#!/usr/bin/env bash
# Disposable HOME and Docker Engine for Percival installation rehearsals.
#
# Plan 10 (docs/plans/10-2026-12-11-percival-user-machine-install.md), Fase 0.
#
# `up` creates a throwaway HOME and a throwaway Docker Engine 27.5.1 daemon
# whose control socket is a Unix socket on the host, so a rehearsal sees a
# local transport. The rehearsal HOME and the socket directory are mounted in
# the fixture container at the same absolute paths, so a bind mount the inner
# Engine resolves to `$HOME/.percival` is the same directory the host sees.
# Nothing touches the operator's real HOME, `~/.percival`, `~/.nanobot`, the
# global Docker context or the live Percival containers.
#
# The outer daemon only owns the uniquely named fixture container. Product
# containers, networks, volumes, claims and writers stay inside the disposable
# Engine. Host ports are published only when `--publish` is given, because a
# live Percival already owns 127.0.0.1:18790 and 127.0.0.1:8765 on the
# rehearsal host used on 2026-12-11.
#
# `up`, `status` and `down` always address the outer daemon: the default
# Docker context, or the endpoint given with `--outer-host`. They ignore an
# inherited `DOCKER_HOST`/`DOCKER_CONTEXT`, so a rehearsal shell that
# evaluated the exports below can still tear the fixture down safely.
#
# Usage:
#   percival-disposable-env.sh up --home DIR [--name NAME] [--socket-dir DIR]
#                                 [--outer-host ENDPOINT] [--publish HOST:CONTAINER]...
#   percival-disposable-env.sh status --name NAME [--socket-dir DIR] [--outer-host ENDPOINT]
#   percival-disposable-env.sh down --name NAME [--home DIR] [--purge-home] [--outer-host ENDPOINT]
#
# `up` prints the environment to evaluate in the rehearsal shell:
#   export HOME=<dir>
#   export DOCKER_HOST=unix://<socket-dir>/docker.sock
#
# Recovery: `down` removes only a container that carries this fixture's label.
# A rehearsal interrupted before `down` leaves the container and the socket
# behind; `status` reports them and `down` removes them. `--purge-home`
# deletes the rehearsal HOME only when it still carries the marker file that
# `up` writes, so a real state directory is never removed by this script.
# A custom `--socket-dir` outside the rehearsal HOME is left in place.

set -euo pipefail

DIND_IMAGE="docker:27.5.1-dind@sha256:aa3df78ecf320f5fafdce71c659f1629e96e9de0968305fe1de670e0ca9176ce"
EXPECTED_SERVER="27.5.1"
FIXTURE_LABEL_KEY="io.percival.fixture"
FIXTURE_LABEL_VALUE="disposable-engine"
FIXTURE_HOME_LABEL="io.percival.fixture.home"
FIXTURE_OPERATOR_HOME_LABEL="io.percival.fixture.operator-home"
HOME_MARKER=".percival-disposable-home"
START_TIMEOUT_SECONDS=60

OUTER_HOST=""

usage() {
  cat <<'EOF'
Usage:
  percival-disposable-env.sh up --home DIR [--name NAME] [--socket-dir DIR] [--outer-host ENDPOINT] [--publish HOST:CONTAINER]...
  percival-disposable-env.sh status --name NAME [--socket-dir DIR] [--outer-host ENDPOINT]
  percival-disposable-env.sh down --name NAME [--home DIR] [--purge-home] [--outer-host ENDPOINT]

up      create the disposable HOME and Engine, then print the exports to evaluate
status  report the fixture container and whether the host reaches the Engine
down    remove the fixture container; --purge-home also removes the rehearsal HOME

up, status and down address the outer daemon: the default Docker context, or
--outer-host. An inherited DOCKER_HOST or DOCKER_CONTEXT is ignored.
EOF
}

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

resolve() {
  local path="$1"
  [ -n "$path" ] || die "empty path"
  if [ -d "$path" ]; then
    (cd "$path" && pwd -P)
    return
  fi
  local parent
  parent="$(dirname "$path")"
  [ -d "$parent" ] || die "parent directory does not exist: $parent"
  printf '%s/%s\n' "$(cd "$parent" && pwd -P)" "$(basename "$path")"
}

outer_docker() {
  if [ -n "$OUTER_HOST" ]; then
    DOCKER_HOST="$OUTER_HOST" docker "$@"
  else
    env -u DOCKER_HOST -u DOCKER_CONTEXT docker "$@"
  fi
}

container_label() {
  outer_docker container inspect --format "{{ index .Config.Labels \"$1\" }}" "$2" 2>/dev/null || true
}

guard_home() {
  local home="$1" operator_home="$2"
  [ "$home" != "$operator_home" ] ||
    die "refusing to use the operator's real HOME as a disposable HOME: $home"
  case "$home" in
    "$operator_home/.percival" | "$operator_home/.percival/"* | "$operator_home/.nanobot" | "$operator_home/.nanobot/"*)
      die "refusing to use live Percival state as a disposable HOME: $home"
      ;;
  esac
}

random_name() {
  printf 'percival-disposable-%s\n' "$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')"
}

cmd_up() {
  local home="" name="" socket_dir="" publish operator_home
  local -a publishes=()
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --home) home="${2:-}"; shift 2 ;;
      --name) name="${2:-}"; shift 2 ;;
      --socket-dir) socket_dir="${2:-}"; shift 2 ;;
      --outer-host) OUTER_HOST="${2:-}"; shift 2 ;;
      --publish) publishes+=("${2:-}"); shift 2 ;;
      -h | --help) usage; exit 0 ;;
      *) die "unknown option: $1" ;;
    esac
  done

  [ -n "$home" ] || die "--home is required"
  operator_home="$(resolve "$HOME")"
  home="$(resolve "$home")"
  guard_home "$home" "$operator_home"
  mkdir -p "$home"
  chmod 700 "$home"
  home="$(resolve "$home")"
  if [ -z "$socket_dir" ]; then
    socket_dir="$home/.engine"
  fi
  socket_dir="$(resolve "$socket_dir")"
  mkdir -p "$socket_dir"
  chmod 700 "$socket_dir"
  socket_dir="$(resolve "$socket_dir")"
  [ -n "$name" ] || name="$(random_name)"
  if outer_docker container inspect "$name" >/dev/null 2>&1; then
    die "container already exists: $name"
  fi
  : >"$home/$HOME_MARKER"

  local -a args=(
    run -d --name "$name"
    --label "$FIXTURE_LABEL_KEY=$FIXTURE_LABEL_VALUE"
    --label "$FIXTURE_HOME_LABEL=$home"
    --label "$FIXTURE_OPERATOR_HOME_LABEL=$operator_home"
    --privileged
    -e DOCKER_TLS_CERTDIR=
    --mount "type=bind,src=$home,dst=$home"
    --mount "type=bind,src=$socket_dir,dst=$socket_dir"
  )
  if [ "${#publishes[@]}" -gt 0 ]; then
    for publish in "${publishes[@]}"; do
      args+=(-p "$publish")
    done
  fi
  args+=(
    "$DIND_IMAGE"
    dockerd
    --host=unix:///var/run/docker.sock
    --host="unix://$socket_dir/docker.sock"
    --host=tcp://127.0.0.1:2375
  )
  outer_docker "${args[@]}" >/dev/null || die "cannot start the disposable Engine: $name"

  local deadline=$((SECONDS + START_TIMEOUT_SECONDS)) server=""
  while [ -z "$server" ]; do
    server="$(outer_docker exec "$name" docker version --format '{{.Server.Version}}' 2>/dev/null || true)"
    if [ -z "$server" ]; then
      [ "$SECONDS" -lt "$deadline" ] ||
        die "disposable Engine did not start within ${START_TIMEOUT_SECONDS}s: $name"
      sleep 1
    fi
  done
  [ "$server" = "$EXPECTED_SERVER" ] || die "unexpected disposable Engine version: $server"

  outer_docker exec "$name" chmod 0666 "$socket_dir/docker.sock" || die "cannot expose the disposable socket"
  local host_server
  host_server="$(DOCKER_HOST="unix://$socket_dir/docker.sock" docker version --format '{{.Server.Version}}')" ||
    die "the host cannot reach the disposable socket: unix://$socket_dir/docker.sock"
  [ "$host_server" = "$EXPECTED_SERVER" ] || die "unexpected Engine version from the host: $host_server"

  printf 'export HOME=%q\n' "$home"
  printf 'export DOCKER_HOST=%q\n' "unix://$socket_dir/docker.sock"
  printf '# disposable Engine %s in container %s; socket %s\n' "$server" "$name" "$socket_dir/docker.sock" >&2
}

cmd_status() {
  local name="" socket_dir=""
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --name) name="${2:-}"; shift 2 ;;
      --socket-dir) socket_dir="${2:-}"; shift 2 ;;
      --outer-host) OUTER_HOST="${2:-}"; shift 2 ;;
      -h | --help) usage; exit 0 ;;
      *) die "unknown option: $1" ;;
    esac
  done
  [ -n "$name" ] || die "--name is required"
  if ! outer_docker container inspect "$name" >/dev/null 2>&1; then
    printf 'container: %s (absent)\n' "$name"
    return 0
  fi
  printf 'container: %s (%s)\n' "$name" "$(outer_docker container inspect --format '{{.State.Status}}' "$name")"
  if [ -z "$socket_dir" ]; then
    local label_home
    label_home="$(container_label "$FIXTURE_HOME_LABEL" "$name")"
    if [ -n "$label_home" ]; then
      socket_dir="$label_home/.engine"
    fi
  fi
  if [ -n "$socket_dir" ]; then
    local server
    server="$(DOCKER_HOST="unix://$socket_dir/docker.sock" docker version --format '{{.Server.Version}}' 2>/dev/null || true)"
    printf 'engine: %s\n' "${server:-unreachable at unix://$socket_dir/docker.sock}"
  else
    printf 'engine: unknown socket directory\n'
  fi
}

cmd_down() {
  local name="" home="" purge=0 label operator_home
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --name) name="${2:-}"; shift 2 ;;
      --home) home="${2:-}"; shift 2 ;;
      --outer-host) OUTER_HOST="${2:-}"; shift 2 ;;
      --purge-home) purge=1; shift ;;
      -h | --help) usage; exit 0 ;;
      *) die "unknown option: $1" ;;
    esac
  done
  [ -n "$name" ] || die "--name is required"
  outer_docker container inspect "$name" >/dev/null 2>&1 || die "container not found: $name"

  label="$(container_label "$FIXTURE_LABEL_KEY" "$name")"
  [ "$label" = "$FIXTURE_LABEL_VALUE" ] ||
    die "refusing to remove a container that is not a disposable fixture: $name"

  if [ -z "$home" ]; then
    home="$(container_label "$FIXTURE_HOME_LABEL" "$name")"
  fi
  operator_home="$(container_label "$FIXTURE_OPERATOR_HOME_LABEL" "$name")"
  if [ -z "$operator_home" ]; then
    operator_home="$(resolve "$HOME")"
  fi
  if [ "$purge" = "1" ]; then
    [ -n "$home" ] || die "--purge-home needs a HOME"
    home="$(resolve "$home")"
    guard_home "$home" "$operator_home"
    if [ -n "${HOME:-}" ] && [ "$(resolve "$HOME")" = "$home" ]; then
      die "refusing to purge the rehearsal HOME while it is the current HOME: $home"
    fi
    [ -f "$home/$HOME_MARKER" ] || die "refusing to purge a HOME without the fixture marker: $home"
  fi

  outer_docker rm -f "$name" >/dev/null || die "cannot remove the fixture container: $name"

  if [ "$purge" = "1" ]; then
    rm -rf -- "$home"
    printf 'removed %s and %s\n' "$name" "$home"
  else
    printf 'removed %s\n' "$name"
    if [ -n "$home" ]; then
      printf 'rehearsal HOME kept: %s\n' "$home"
    fi
  fi
}

main() {
  local command="${1:-}"
  if [ "$#" -gt 0 ]; then
    shift
  fi
  case "$command" in
    up) cmd_up "$@" ;;
    status) cmd_status "$@" ;;
    down) cmd_down "$@" ;;
    -h | --help | help | "") usage ;;
    *) die "unknown command: $command" ;;
  esac
}

main "$@"
