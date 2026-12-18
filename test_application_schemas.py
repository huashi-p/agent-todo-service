from datetime import datetime, timezone

import main
from models import ApplicationStatusEvent
from schemas import (
    ApplicationDetailResponse,
    ApplicationListResponse,
)


def test_status_event_no_longer_has_event_date():
    assert "event_date" not in ApplicationStatusEvent.__table__.columns
    assert "created_at" in ApplicationStatusEvent.__table__.columns


def test_application_response_models_are_registered():
    schema = main.app.openapi()
    components = schema["components"]["schemas"]

    assert "ApplicationListResponse" in components
    assert "ApplicationDetailResponse" in components
    assert "ApplicationTaskResponse" in components
    assert "ApplicationStatusEventResponse" in components


def test_application_detail_response_accepts_api_payload():
    now = datetime.now(timezone.utc)
    response = ApplicationDetailResponse.model_validate(
        {
            "id": 1,
            "company": "测试公司",
            "title": "后端实习生",
            "location": "深圳",
            "source_url": None,
            "current_status": "applied",
            "deadline": None,
            "requirements": ["熟悉 Python"],
            "created_at": now,
            "updated_at": now,
            "history": [
                {
                    "from_status": None,
                    "to_status": "applied",
                    "note": "创建投递",
                    "created_at": now,
                }
            ],
            "tasks": [],
        }
    )

    assert response.company == "测试公司"


def test_application_list_response_accepts_empty_list():
    response = ApplicationListResponse.model_validate(
        {
            "count": 0,
            "applications": [],
        }
    )

    assert response.count == 0
