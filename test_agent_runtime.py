import asyncio
from types import SimpleNamespace

import agent


def test_single_tool_timeout_returns_tool_result(monkeypatch):
    async def slow_tool():
        await asyncio.sleep(1)
        return "完成"

    monkeypatch.setitem(
        agent.TOOL_FUNCTIONS,
        "slow_tool",
        slow_tool,
    )
    monkeypatch.setitem(
        agent.TOOL_TIMEOUTS,
        "slow_tool",
        0.01,
    )

    result = asyncio.run(
        agent.execute_tool_call("slow_tool", {})
    )

    assert "工具执行超时" in result
    assert "slow_tool" in result


def test_empty_final_content_has_fallback(monkeypatch):
    async def fake_context(*args, **kwargs):
        return SimpleNamespace(
            messages=[
                {
                    "role": "user",
                    "content": "测试空回答",
                }
            ]
        )

    async def fake_create(*args, **kwargs):
        message = SimpleNamespace(
            content=None,
            tool_calls=[],
        )
        return SimpleNamespace(
            choices=[
                SimpleNamespace(message=message),
            ]
        )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=fake_create
            )
        )
    )

    monkeypatch.setattr(
        agent,
        "build_context",
        fake_context,
    )
    monkeypatch.setattr(agent, "client", fake_client)

    result = asyncio.run(
        agent.run_agent("测试空回答")
    )

    assert result == "模型没有返回文字回答，请重试。"
