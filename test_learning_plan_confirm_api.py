import json

from fastapi.testclient import TestClient

import main


client = TestClient(main.app)


def test_confirm_endpoint_uses_cached_draft_saver(monkeypatch):
    captured = {}

    async def fake_save(
        application_id,
        available_hours_per_week=10,
        confirmed=False,
    ):
        captured.update(
            {
                "application_id": application_id,
                "confirmed": confirmed,
                "hours": available_hours_per_week,
            }
        )
        return json.dumps(
            {
                "ok": True,
                "saved": True,
            }
        )

    monkeypatch.setenv("APP_AUTH_ENABLED", "true")
    monkeypatch.setenv("APP_USERNAME", "tester")
    monkeypatch.setenv("APP_PASSWORD", "secret")
    monkeypatch.setattr(
        main,
        "save_grounded_learning_plan",
        fake_save,
    )

    response = client.post(
        "/api/applications/7/learning-plan",
        auth=("tester", "secret"),
        json={
            "available_hours_per_week": 12,
            "confirmed": True,
        },
    )

    assert response.status_code == 200
    assert response.json()["saved"] is True
    assert captured == {
        "application_id": 7,
        "confirmed": True,
        "hours": 12,
    }


def test_confirm_endpoint_reports_expired_draft(monkeypatch):
    async def fake_save(*args, **kwargs):
        return json.dumps(
            {
                "ok": False,
                "error_code": "draft_not_found",
                "message": "联网计划草稿已过期，请重新生成",
            },
            ensure_ascii=False,
        )

    monkeypatch.setenv("APP_AUTH_ENABLED", "true")
    monkeypatch.setenv("APP_USERNAME", "tester")
    monkeypatch.setenv("APP_PASSWORD", "secret")
    monkeypatch.setattr(
        main,
        "save_grounded_learning_plan",
        fake_save,
    )

    response = client.post(
        "/api/applications/7/learning-plan",
        auth=("tester", "secret"),
        json={
            "available_hours_per_week": 10,
            "confirmed": True,
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"]["error_code"] == (
        "draft_not_found"
    )


def test_get_grounded_draft_restores_cached_content(monkeypatch):
    draft = {
        "items": [
            {
                "title": "熟悉 Excel 学习建议",
            }
        ],
        "available_hours_per_week": 12,
    }

    async def fake_get_draft(application_id):
        return {
            "ok": True,
            "draft": draft,
        }

    monkeypatch.setenv("APP_AUTH_ENABLED", "true")
    monkeypatch.setenv("APP_USERNAME", "tester")
    monkeypatch.setenv("APP_PASSWORD", "secret")
    monkeypatch.setattr(
        main,
        "get_grounded_learning_plan_draft",
        fake_get_draft,
    )

    response = client.get(
        "/api/applications/7/learning-plan/grounded-draft",
        auth=("tester", "secret"),
    )

    assert response.status_code == 200
    assert response.json()["draft"] == draft
