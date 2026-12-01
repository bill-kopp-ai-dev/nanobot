"""Queued WebUI inputs keep the workspace authority of their own turn."""

import asyncio
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from nanobot.agent.context import TranscriptInput
from nanobot.agent.loop import AgentLoop
from nanobot.agent.tools.base import Tool
from nanobot.agent.tools.context import RequestContext
from nanobot.bus.events import InboundMessage
from nanobot.bus.queue import MessageBus
from nanobot.providers.base import GenerationSettings, LLMResponse, ToolCallRequest
from nanobot.security.workspace_access import (
    WORKSPACE_SCOPE_METADATA_KEY,
    current_workspace_scope,
)
from nanobot.session.manager import SessionManager


class _ScopeProbe(Tool):
    def __init__(self) -> None:
        self.seen: list[str] = []

    @property
    def name(self) -> str:
        return "scope_probe"

    @property
    def description(self) -> str:
        return "Record the workspace bound to this tool call."

    @property
    def parameters(self) -> dict:
        return {"type": "object", "properties": {}}

    async def execute(self, **kwargs: object) -> str:
        scope = current_workspace_scope()
        assert scope is not None
        self.seen.append(str(scope.project_path))
        return scope.access_mode


def _scope(path: Path, mode: str = "restricted") -> dict[str, str]:
    return {"project_path": str(path), "access_mode": mode}


def _message(content: str, scope: dict[str, str] | None) -> InboundMessage:
    metadata = {}
    if scope is not None:
        metadata[WORKSPACE_SCOPE_METADATA_KEY] = scope
    return InboundMessage(
        channel="websocket",
        sender_id="user",
        chat_id="topic",
        content=content,
        metadata=metadata,
    )


def _loop(tmp_path: Path, probe: _ScopeProbe) -> AgentLoop:
    provider = MagicMock()
    provider.get_default_model.return_value = "test-model"
    provider.generation = GenerationSettings(max_tokens=100)
    provider.can_resume_conversation_state.return_value = False
    provider.estimate_prompt_tokens.return_value = (10, "test")
    workspace = tmp_path / "default"
    workspace.mkdir()
    agent = AgentLoop(
        bus=MessageBus(),
        provider=provider,
        workspace=workspace,
        model="test-model",
        session_manager=SessionManager(tmp_path / "sessions"),
    )
    agent.tools.register(probe)
    return agent


async def _run_turn(agent: AgentLoop, content: str, scope: dict[str, str], pending):
    runtime = agent.llm_runtime()
    session = agent.sessions.get_or_create("websocket:topic")
    session.metadata[WORKSPACE_SCOPE_METADATA_KEY] = scope
    return await agent._run_agent_loop(
        TranscriptInput(
            history=[{"role": "user", "content": content}],
            current_message=None,
        ),
        runtime=runtime,
        session=session,
        pending_queue=pending,
        request_context=RequestContext(
            channel="websocket",
            chat_id="topic",
            session_key="websocket:topic",
            runtime=runtime,
            metadata={WORKSPACE_SCOPE_METADATA_KEY: scope},
        ),
    )


@pytest.mark.asyncio
async def test_same_scope_prefix_injects_and_divergent_scope_waits(tmp_path: Path) -> None:
    project_a = tmp_path / "project-a"
    project_b = tmp_path / "project-b"
    project_a.mkdir()
    project_b.mkdir()
    scope_a = _scope(project_a)
    scope_b = _scope(project_b, "full")
    probe = _ScopeProbe()
    agent = _loop(tmp_path, probe)
    calls = 0

    async def chat_stream_with_retry(**kwargs: object) -> LLMResponse:
        nonlocal calls
        calls += 1
        if calls % 2 == 1:
            return LLMResponse(
                content=None,
                tool_calls=[ToolCallRequest(id=f"call-{calls}", name="scope_probe", arguments={})],
            )
        return LLMResponse(content=f"done-{calls}", tool_calls=[])

    agent.provider.chat_stream_with_retry = chat_stream_with_retry

    pending: asyncio.Queue[InboundMessage] = asyncio.Queue()
    for item in (
        _message("a2", scope_a),
        _message("b", scope_b),
        _message("a3", scope_a),
    ):
        pending.put_nowait(item)

    try:
        await _run_turn(agent, "a1", scope_a, pending)
        assert [item.content for item in pending._queue] == ["b", "a3"]
        assert probe.seen == [str(project_a.resolve())]

        next_b = pending.get_nowait()
        await _run_turn(agent, next_b.content, scope_b, pending)
        assert [item.content for item in pending._queue] == ["a3"]
        assert probe.seen[-1] == str(project_b.resolve())

        next_a = pending.get_nowait()
        await _run_turn(agent, next_a.content, scope_a, pending)
        assert pending.empty()
        assert probe.seen == [
            str(project_a.resolve()),
            str(project_b.resolve()),
            str(project_a.resolve()),
        ]
    finally:
        await agent.aclose()


@pytest.mark.asyncio
async def test_scope_barrier_restores_fifo_when_conversion_fails(tmp_path: Path) -> None:
    project_a = tmp_path / "project-a"
    project_a.mkdir()
    scope_a = _scope(project_a)
    probe = _ScopeProbe()
    agent = _loop(tmp_path, probe)
    pending: asyncio.Queue[InboundMessage] = asyncio.Queue()
    pending.put_nowait(_message("a2", scope_a))
    pending.put_nowait(_message("a3", scope_a))
    original = agent._resolve_runtime_context_for_request
    calls = 0

    async def fail_second(request, tools):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise asyncio.CancelledError()
        return await original(request, tools)

    agent._resolve_runtime_context_for_request = fail_second

    try:
        with pytest.raises(asyncio.CancelledError):
            await _run_turn(agent, "a1", scope_a, pending)
        assert [item.content for item in pending._queue] == ["a2", "a3"]
    finally:
        await agent.aclose()
