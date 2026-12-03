"""Phase 1 verification tests: Direct and schema validation of endpoints."""
import pytest
from backend.app.main import app, health_check, system_info
from backend.app.core.config import settings


def test_health_check_direct():
    """Verify health check logic returns healthy status, version, and embedding config."""
    data = health_check()
    assert data["status"] == "healthy"
    assert "Supply Chain Disruption Response Agent" in data["project"]
    assert data["version"] == "1.3.0"
    assert data["embedding_model"] == settings.EMBEDDING_MODEL_NAME
    assert data["top_k_chunks"] == 3


def test_system_info_direct():
    """Verify system info exposes all 8 mandatory LangGraph nodes, 5 roles, and 4 constraints."""
    data = system_info()
    assert data["brd_version"] == "1.3"
    assert len(data["mandatory_nodes"]) == 8
    assert "Signal Intake Node" in data["mandatory_nodes"]
    assert "Manager Approval Node" in data["mandatory_nodes"]
    assert len(data["mandatory_roles"]) == 5
    assert "Supply-Chain Manager" in data["mandatory_roles"]
    assert "Domain Expert" in data["mandatory_roles"]
    assert len(data["deterministic_constraints"]) == 4


def test_core_settings():
    """Verify Pydantic settings are correctly loaded from environment."""
    assert settings.VERSION == "1.3.0"
    assert settings.TOP_K_CHUNKS == 3
    assert settings.CHUNK_SIZE == 700
    assert settings.CHUNK_OVERLAP == 80
    assert settings.MAX_LATENCY_SECONDS == 60
    assert "http://localhost:5173" in settings.cors_origins
