from __future__ import annotations

import pytest

from nanobot.mcp_docker.contracts import SpawnResources
from nanobot.mcp_docker.resource_policy import (
    DEFAULT_MEMORY_LIMIT_MB,
    MEMORY_LIMIT_ENV,
    ResourcePolicyError,
    SpawnResourcePolicy,
    load_spawn_resource_policy,
)


def test_default_ceiling_bounds_every_spawned_container() -> None:
    policy = load_spawn_resource_policy("")
    assert policy.memory_limit_mb == DEFAULT_MEMORY_LIMIT_MB
    limits = policy.effective(None, host_cpus=12)
    assert limits.memory_mb == DEFAULT_MEMORY_LIMIT_MB
    assert limits.cpus is None


def test_deployment_ceiling_overrides_the_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(MEMORY_LIMIT_ENV, "2048")
    assert load_spawn_resource_policy().memory_limit_mb == 2048
    monkeypatch.setenv(MEMORY_LIMIT_ENV, "not-a-number")
    with pytest.raises(ResourcePolicyError):
        load_spawn_resource_policy()
    monkeypatch.setenv(MEMORY_LIMIT_ENV, "0")
    with pytest.raises(ResourcePolicyError):
        load_spawn_resource_policy()


def test_declared_profile_may_narrow_the_ceiling_but_never_raise_it() -> None:
    policy = SpawnResourcePolicy(memory_limit_mb=1024)
    narrowed = policy.effective(SpawnResources(memory_mb=256), host_cpus=12)
    assert narrowed.memory_mb == 256
    with pytest.raises(ResourcePolicyError, match="exceeds the broker ceiling"):
        policy.effective(SpawnResources(memory_mb=4096), host_cpus=12)


def test_declared_cpu_limit_cannot_exceed_the_host() -> None:
    policy = SpawnResourcePolicy(memory_limit_mb=1024)
    assert policy.effective(SpawnResources(memory_mb=512, cpus=2.0), host_cpus=12).cpus == 2.0
    with pytest.raises(ResourcePolicyError, match="exceeds the host CPU count"):
        policy.effective(SpawnResources(memory_mb=512, cpus=64.0), host_cpus=12)


def test_spawn_flags_cap_swap_at_the_memory_limit() -> None:
    policy = SpawnResourcePolicy(memory_limit_mb=1024)
    args = policy.docker_args(SpawnResources(memory_mb=512))
    assert args == [
        "--memory=536870912",
        "--memory-swap=536870912",
    ]
    assert "--cpus=1.5" in policy.docker_args(SpawnResources(memory_mb=512, cpus=1.5))
