"""Broker-owned ceiling for the resources an MCP container may use.

The broker is the only component that creates MCP containers, so it owns the
maximum a spawned server may consume. A catalog manifest may narrow that
ceiling for its own app; catalog metadata never raises it.

Without a ceiling an MCP server inherits the host's whole memory, so a leak in
one server can trigger the host OOM killer and take down the gateway, the
broker and the machine together. A per-container ceiling keeps that failure
inside the offending container.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from nanobot.mcp_docker.contracts import SpawnResources

DEFAULT_MEMORY_LIMIT_MB = 1024
MEMORY_LIMIT_ENV = "PERCIVAL_MCP_MEMORY_LIMIT_MB"


class ResourcePolicyError(ValueError):
    """The broker resource ceiling or a declared profile is invalid."""


@dataclass(frozen=True)
class SpawnResourcePolicy:
    """The maximum memory and CPU an MCP container may use."""

    memory_limit_mb: int
    cpu_limit: float | None = None

    @property
    def memory_limit_bytes(self) -> int:
        return self.memory_limit_mb * 1024 * 1024

    def effective(self, declared: SpawnResources | None, *, host_cpus: int) -> SpawnResources:
        """Resolve the limit a container may use.

        A declared manifest profile may only narrow the broker ceiling. A
        profile that asks for more is rejected instead of being clamped, so a
        manifest cannot silently trade a bound for an unbounded container.
        """
        memory_mb = self.memory_limit_mb if declared is None else declared.memory_mb
        if memory_mb > self.memory_limit_mb:
            raise ResourcePolicyError("declared memory limit exceeds the broker ceiling")
        cpus = declared.cpus if declared is not None else None
        if cpus is not None and cpus > host_cpus:
            raise ResourcePolicyError("declared CPU limit exceeds the host CPU count")
        return SpawnResources(memory_mb=memory_mb, cpus=cpus)

    def docker_args(self, limits: SpawnResources) -> list[str]:
        """Return the container flags that enforce the resolved limits.

        Swap is capped at the memory limit, which disables swap for the
        container: an MCP that exceeds its ceiling is OOM-killed on its own
        instead of pushing the host into swap pressure.
        """
        memory_bytes = limits.memory_mb * 1024 * 1024
        args = [f"--memory={memory_bytes}", f"--memory-swap={memory_bytes}"]
        if limits.cpus is not None:
            args.append(f"--cpus={limits.cpus:g}")
        return args


def load_spawn_resource_policy(value: str | None = None) -> SpawnResourcePolicy:
    """Read the broker ceiling from its own deployment environment.

    The ceiling is operational policy owned by the deployment, so it is
    provisioned as an environment value rather than as catalog or client
    metadata. An absent value keeps the conservative built-in default.
    """
    raw = value if value is not None else os.environ.get(MEMORY_LIMIT_ENV, "")
    if not raw.strip():
        return SpawnResourcePolicy(memory_limit_mb=DEFAULT_MEMORY_LIMIT_MB)
    try:
        memory_limit_mb = int(raw)
    except ValueError as exc:
        raise ResourcePolicyError("broker memory ceiling is not an integer") from exc
    if memory_limit_mb < 1:
        raise ResourcePolicyError("broker memory ceiling must be positive")
    return SpawnResourcePolicy(memory_limit_mb=memory_limit_mb)
