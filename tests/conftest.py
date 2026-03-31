"""Shared test fixtures."""

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def mock_db():
    """Create a mock MongoDB database for testing."""
    from mongomock_motor import AsyncMongoMockClient

    client = AsyncMongoMockClient()
    db = client["ml_dc_test"]
    yield db
    client.close()


@pytest_asyncio.fixture
async def sample_patient_doc():
    """Sample patient document for testing."""
    return {
        "name": "Test Patient",
        "phone": "+911234567890",
        "email": "test@example.com",
        "date_of_birth": datetime(1990, 1, 1, tzinfo=timezone.utc),
        "emergency_contacts": [
            {"name": "Emergency Contact", "phone": "+919876543210", "relationship": "spouse"}
        ],
        "primary_physician": {
            "name": "Dr. Test",
            "phone": "+919876543211",
            "facility": "Test Hospital",
        },
        "insurance": {
            "provider": "Star Health",
            "policy_number": "TEST-001",
            "group_number": "GRP-001",
            "coverage_details": {"generic_medications": True},
        },
        "discharge_date": datetime(2026, 3, 25, tzinfo=timezone.utc),
        "diagnosis": ["Hypertension", "Type 2 Diabetes"],
        "medications": [
            {"name": "Metformin", "dosage": "500mg", "frequency": "Twice daily"},
            {"name": "Amlodipine", "dosage": "5mg", "frequency": "Once daily"},
        ],
        "follow_up_appointments": [
            {"specialty": "Cardiology", "status": "pending"},
            {"specialty": "Endocrinology", "status": "pending"},
        ],
    }
