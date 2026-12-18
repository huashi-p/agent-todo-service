import asyncio
import inspect
import json

import plan_service
from learning_plan_service import build_playbook_plan_item
from reflection_service import reflect_match_result


def test_reflection_accepts_not_applicable():
    result = json.loads(
        reflect_match_result(
            {
                "matches": [
                    {
                        "requirement": "吃苦耐劳",
                        "match_status": "not_applicable",
                        "evidence": [],
                    }
                ]
            }
        )
    )

    assert result["ok"] is True
    assert result["issues"] == []


def test_reflection_rejects_evidence_for_not_applicable():
    result = json.loads(
        reflect_match_result(
            {
                "matches": [
                    {
                        "requirement": "吃苦耐劳",
                        "match_status": "not_applicable",
                        "evidence": [
                            {
                                "evidence_id": 1,
                                "quote": "自述",
                            }
                        ],
                    }
                ]
            }
        )
    )

    assert result["ok"] is False
    assert "not_applicable 不应包含证据" in (
        result["issues"][0]
    )


def test_preparation_plan_uses_model_matching(monkeypatch):
    async def fake_match(application_id):
        return json.dumps(
            {
                "application_id": application_id,
                "matches": [
                    {
                        "requirement": "熟悉 FastAPI",
                        "match_status": "missing",
                    },
                    {
                        "requirement": "吃苦耐劳",
                        "match_status": "not_applicable",
                    },
                ],
            },
            ensure_ascii=False,
        )

    monkeypatch.setattr(
        plan_service,
        "match_resume_evidence_with_model",
        fake_match,
    )

    assert inspect.iscoroutinefunction(
        plan_service.build_preparation_plan
    )

    result = json.loads(
        asyncio.run(
            plan_service.build_preparation_plan(7)
        )
    )

    assert len(result["tasks"]) == 1
    assert result["tasks"][0]["task_type"] == "skill_gap"
    assert "FastAPI" in result["tasks"][0]["title"]


def test_playbook_template_is_optional():
    python_item = build_playbook_plan_item(
        {
            "requirement": "熟悉 Python",
            "match_status": "missing",
            "evidence": [],
        }
    )
    fastapi_item = build_playbook_plan_item(
        {
            "requirement": "熟悉 FastAPI",
            "match_status": "missing",
            "evidence": [],
        }
    )

    assert python_item["playbook_key"] == "python"
    assert fastapi_item is None
