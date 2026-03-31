"""Integration tests for API endpoints using mongomock."""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.db.connection import _client, _db
from app.main import app


@pytest_asyncio.fixture
async def client():
    """Create a test client with a mock MongoDB."""
    from mongomock_motor import AsyncMongoMockClient
    import app.db.connection as conn

    # Patch the DB connection
    mock_client = AsyncMongoMockClient()
    conn._client = mock_client
    conn._db = mock_client["ml_dc_test"]

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    mock_client.close()
    conn._client = None
    conn._db = None


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_create_and_get_patient(client):
    # Create
    resp = await client.post(
        "/api/v1/patients/",
        json={
            "name": "Test Patient",
            "phone": "+911234567890",
            "email": "test@example.com",
            "diagnosis": ["Hypertension"],
            "medications": [
                {"name": "Amlodipine", "dosage": "5mg", "frequency": "Once daily"}
            ],
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Test Patient"
    patient_id = data["id"]

    # Get
    resp = await client.get(f"/api/v1/patients/{patient_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test Patient"


@pytest.mark.asyncio
async def test_update_patient(client):
    # Create first
    resp = await client.post(
        "/api/v1/patients/",
        json={"name": "Original Name", "phone": "+910000000001"},
    )
    patient_id = resp.json()["id"]

    # Update
    resp = await client.patch(
        f"/api/v1/patients/{patient_id}",
        json={"name": "Updated Name"},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated Name"


@pytest.mark.asyncio
async def test_patient_not_found(client):
    resp = await client.get("/api/v1/patients/000000000000000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_patients(client):
    # Create 2 patients
    await client.post("/api/v1/patients/", json={"name": "Patient A", "phone": "+910000000002"})
    await client.post("/api/v1/patients/", json={"name": "Patient B", "phone": "+910000000003"})

    resp = await client.get("/api/v1/patients/")
    assert resp.status_code == 200
    patients = resp.json()
    assert len(patients) >= 2


@pytest.mark.asyncio
async def test_auth_register_and_login(client):
    # Register
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@test.com",
            "password": "strongpass123",
            "name": "Test User",
            "role": "patient",
        },
    )
    assert resp.status_code == 201
    tokens = resp.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens

    # Login
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "user@test.com", "password": "strongpass123"},
    )
    assert resp.status_code == 200
    tokens = resp.json()
    assert "access_token" in tokens

    # Get me
    resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert resp.status_code == 200
    assert resp.json()["email"] == "user@test.com"


@pytest.mark.asyncio
async def test_auth_login_wrong_password(client):
    # Register first
    await client.post(
        "/api/v1/auth/register",
        json={"email": "wrong@test.com", "password": "correct", "name": "User"},
    )

    # Login with wrong password
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "wrong@test.com", "password": "incorrect"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_auth_duplicate_email(client):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "dupe@test.com", "password": "pass", "name": "User"},
    )

    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": "dupe@test.com", "password": "pass2", "name": "User2"},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_auth_me_no_token(client):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_alerts_empty_list(client):
    resp = await client.post("/api/v1/patients/", json={"name": "Alert Patient", "phone": "+910000000004"})
    patient_id = resp.json()["id"]

    resp = await client.get(f"/api/v1/alerts/{patient_id}")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_dashboard(client):
    resp = await client.post(
        "/api/v1/patients/",
        json={
            "name": "Dashboard Patient",
            "phone": "+910000000005",
            "follow_up_appointments": [
                {"specialty": "Cardiology", "status": "completed"},
                {"specialty": "Neurology", "status": "pending"},
            ],
        },
    )
    patient_id = resp.json()["id"]

    resp = await client.get(f"/api/v1/patients/{patient_id}/dashboard")
    assert resp.status_code == 200
    data = resp.json()
    assert data["recovery_progress_percent"] == 50
    assert data["documents_count"] == 0
