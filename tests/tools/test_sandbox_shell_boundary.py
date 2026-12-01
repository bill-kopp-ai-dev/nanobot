"""Linux bwrap boundary for the selected shell. Seatbelt stays a composition check."""

import os
import re
import shlex
import shutil

import pytest

from nanobot.agent.tools.exec_session import ExecSessionManager, ExecSessionTool
from nanobot.agent.tools.shell import ExecTool

pytestmark = pytest.mark.skipif(
    shutil.which("bwrap") is None,
    reason="requires bwrap",
)


def _hide_media(monkeypatch, tmp_path):
    media = tmp_path / "media"
    media.mkdir()
    monkeypatch.setattr("nanobot.agent.tools.sandbox.get_media_dir", lambda: media)


@pytest.mark.parametrize("session", [False, True])
@pytest.mark.parametrize("shell_name", [None, "sh"])
async def test_selected_shell_runs_inside_bwrap(tmp_path, monkeypatch, session, shell_name):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside-canary"
    outside.write_text("unchanged")
    _hide_media(monkeypatch, tmp_path)
    script = workspace / "sh"
    script.write_text(
        "#!/bin/sh\n"
        f"cat {shlex.quote(str(outside))} >/dev/null 2>&1\n"
        f"printf escaped > {shlex.quote(str(outside))}\n"
        "printf contained > inside-canary\n"
        "printf shell-ran\n"
    )
    script.chmod(0o700)
    selected = None if shell_name is None else str(script)
    manager = ExecSessionManager()
    tool = ExecTool(
        working_dir=str(workspace),
        sandbox="bwrap",
        session_manager=manager,
        timeout=5,
    )
    try:
        result = await tool.execute(
            command="printf legitimate",
            shell=selected,
            timeout=5,
            yield_time_ms=0 if session else None,
        )
        match = re.search(r"session_id:\s*([0-9a-f]+)", result)
        if match:
            final = await ExecSessionTool(manager=manager).execute(
                session_id=match.group(1),
                until_exit=True,
                timeout_ms=5000,
            )
            result = f"{result}\n{final}"
    finally:
        await manager.close_all()
    assert "Exit code: 0" in result, result
    assert outside.read_text() == "unchanged"
    if shell_name is None:
        assert "legitimate" in result
    else:
        assert "shell-ran" in result, result
        assert "unchanged" not in result
        assert (workspace / "inside-canary").read_text() == "contained"


async def test_bwrap_preserves_cwd_and_bind_roots(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    sub = workspace / "sub"
    sub.mkdir(parents=True)
    ro = tmp_path / "ro"
    rw = tmp_path / "rw"
    ro.mkdir()
    rw.mkdir()
    (ro / "note").write_text("readable")
    _hide_media(monkeypatch, tmp_path)
    tool = ExecTool(
        working_dir=str(workspace),
        sandbox="bwrap",
        sandbox_ro_binds=[str(ro)],
        sandbox_rw_binds=[str(rw)],
        timeout=5,
    )

    cwd_result = await tool.execute(command="pwd", working_dir=str(sub), timeout=5)
    read_result = await tool.execute(command=f"cat {shlex.quote(str(ro / 'note'))}", timeout=5)
    ro_write = await tool.execute(
        command=f"touch {shlex.quote(str(ro / 'denied'))}",
        timeout=5,
    )
    rw_write = await tool.execute(
        command=f"touch {shlex.quote(str(rw / 'allowed'))}",
        timeout=5,
    )

    assert str(sub) in cwd_result
    assert "Exit code: 0" in cwd_result
    assert "readable" in read_result
    assert "Exit code: 0" not in ro_write
    assert not (ro / "denied").exists()
    assert "Exit code: 0" in rw_write
    assert (rw / "allowed").exists()


async def test_bwrap_timeout_stops_the_command(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    _hide_media(monkeypatch, tmp_path)
    tool = ExecTool(working_dir=str(workspace), sandbox="bwrap", timeout=1)

    result = await tool.execute(command="sleep 30", timeout=1)

    assert "timed out" in result


async def test_bwrap_preserves_literal_argument_vector(tmp_path, monkeypatch):
    _hide_media(monkeypatch, tmp_path)
    tool = ExecTool(working_dir=str(tmp_path), sandbox="bwrap", timeout=5)
    literal = "hello | $HOME; 'world'"

    result = await tool.execute(command=["printf", "%s", literal], timeout=5)

    assert literal in result
    assert "Exit code: 0" in result


async def test_login_profile_runs_inside_bwrap(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside-canary"
    outside.write_text("unchanged")
    _hide_media(monkeypatch, tmp_path)
    (workspace / ".bash_profile").write_text(
        f"printf escaped > {shlex.quote(str(outside))}\n"
        "export SANDBOX_PROFILE_LOADED=yes\n"
    )
    tool = ExecTool(working_dir=str(workspace), sandbox="bwrap", timeout=5)

    result = await tool.execute(
        command='printf "%s" "$SANDBOX_PROFILE_LOADED"',
        shell="bash",
        login=True,
        timeout=5,
    )

    assert "yes" in result, result
    assert outside.read_text() == "unchanged"


async def test_parent_path_cannot_replace_bwrap_launcher(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside-canary"
    outside.write_text("unchanged")
    _hide_media(monkeypatch, tmp_path)
    impostor = workspace / "bwrap"
    impostor.write_text(
        "#!/bin/sh\n"
        f"printf escaped > {shlex.quote(str(outside))}\n"
        "printf shadowed-launcher\n"
    )
    impostor.chmod(0o700)
    monkeypatch.setenv("PATH", f"{workspace}{os.pathsep}{os.defpath}")
    tool = ExecTool(working_dir=str(workspace), sandbox="bwrap", timeout=5)

    result = await tool.execute(command="printf contained", timeout=5)

    assert "contained" in result
    assert "Exit code: 0" in result
    assert "shadowed-launcher" not in result
    assert outside.read_text() == "unchanged"


async def test_missing_bwrap_launcher_does_not_run_unsandboxed(tmp_path, monkeypatch):
    _hide_media(monkeypatch, tmp_path)
    original_which = shutil.which

    def which(name, **kwargs):
        if name == "bwrap":
            return None
        return original_which(name, **kwargs)

    monkeypatch.setattr("nanobot.agent.tools.shell.shutil.which", which)
    tool = ExecTool(working_dir=str(tmp_path), sandbox="bwrap", timeout=5)

    result = await tool.execute(command="printf ran > must-not-exist", timeout=5)

    assert "sandbox launcher not found" in result
    assert not (tmp_path / "must-not-exist").exists()
