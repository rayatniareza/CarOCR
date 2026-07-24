import pytest
import cv2
import json
from fastapi.testclient import TestClient
from app.main import app
from tests.synthetic_data import create_synthetic_vehicle_card


@pytest.fixture
def client():
    return TestClient(app)


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "status" in response.json()
    assert response.json()["status"] == "running"


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["offline"] is True


def test_readiness_endpoint(client):
    response = client.get("/ready")
    # It will initialize the mock or PaddleOCR on demand
    assert response.status_code in (200, 503)
    if response.status_code == 200:
        assert response.json()["status"] == "ready"


def test_ocr_pipeline_vehicle_card(client):
    # Create a synthetic vehicle card
    card_img = create_synthetic_vehicle_card()
    _, img_bytes = cv2.imencode(".jpg", card_img)

    # Call endpoint
    files = {"file": ("vehicle_card.jpg", img_bytes.tobytes(), "image/jpeg")}
    response = client.post("/api/v1/documents/vehicle-card?debug=true", files=files)

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["documentType"] == "VehicleCard"
    assert "overallConfidence" in data
    assert "processingTimeMs" in data
    assert "fields" in data
    assert "rawText" in data

    # Check some fields
    fields = {f["name"]: f for f in data["fields"]}
    assert "VIN" in fields
    assert "EngineNumber" in fields
    assert "ChassisNumber" in fields
    assert "Color" in fields
    assert "Fuel" in fields
