from fastapi.testclient import TestClient

from app import app, _build_diagram_svg

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_design_stream_endpoint() -> None:
    response = client.post(
        "/design/stream",
        json={"prompt": "Design a secure multi-tenant SaaS platform"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    body = response.text
    assert "Architect" in body or "Reviewer" in body or "architecture-diagram" in body


def test_diagram_changes_with_prompt() -> None:
    saas_svg = _build_diagram_svg("Design a SaaS platform", "Multi-tenant SaaS architecture")
    iot_svg = _build_diagram_svg("Design an IoT system", "IoT edge platform")

    assert "Multi-tenant SaaS" in saas_svg
    assert "IoT Edge Platform" in iot_svg
    assert saas_svg != iot_svg
    assert saas_svg.count("class='node'") >= 6
