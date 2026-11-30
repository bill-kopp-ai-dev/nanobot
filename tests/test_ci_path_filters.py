from pathlib import Path


def test_a002_harness_selects_the_docker_and_broker_jobs() -> None:
    """An isolated edit of the I2 harness must not fall through to scripts/*."""
    workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    broker_arm = next(
        line for line in workflow.splitlines() if "scripts/percival-f2-*" in line
    )
    assert "scripts/percival-i2-runtime-smoke.py" in broker_arm
    generic = next(line for line in workflow.splitlines() if line.strip().startswith("tests/*|"))
    assert "percival-i2-runtime-smoke.py" not in generic
    assert workflow.index(broker_arm) < workflow.index(generic)
