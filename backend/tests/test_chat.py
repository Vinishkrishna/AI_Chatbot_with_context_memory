"""
Tests for chat endpoints
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_session(authenticated_client: AsyncClient):
    """Test creating a new chat session."""
    response = await authenticated_client.post(
        "/api/v1/chat/sessions",
        json={"title": "Test Conversation"}
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Conversation"
    assert "id" in data


@pytest.mark.asyncio
async def test_get_sessions(authenticated_client: AsyncClient):
    """Test getting all sessions."""
    # Create a session first
    await authenticated_client.post(
        "/api/v1/chat/sessions",
        json={"title": "Test Session"}
    )
    
    response = await authenticated_client.get("/api/v1/chat/sessions")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_get_session_by_id(authenticated_client: AsyncClient):
    """Test getting a specific session."""
    # Create a session
    create_response = await authenticated_client.post(
        "/api/v1/chat/sessions",
        json={"title": "Test Session"}
    )
    session_id = create_response.json()["id"]
    
    # Get the session
    response = await authenticated_client.get(f"/api/v1/chat/sessions/{session_id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["session"]["id"] == session_id


@pytest.mark.asyncio
async def test_delete_session(authenticated_client: AsyncClient):
    """Test deleting a session."""
    # Create a session
    create_response = await authenticated_client.post(
        "/api/v1/chat/sessions",
        json={"title": "Test Session"}
    )
    session_id = create_response.json()["id"]
    
    # Delete the session
    response = await authenticated_client.delete(f"/api/v1/chat/sessions/{session_id}")
    
    assert response.status_code == 204
    
    # Verify it's deleted
    get_response = await authenticated_client.get(f"/api/v1/chat/sessions/{session_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_update_session(authenticated_client: AsyncClient):
    """Test updating a session."""
    # Create a session
    create_response = await authenticated_client.post(
        "/api/v1/chat/sessions",
        json={"title": "Original Title"}
    )
    session_id = create_response.json()["id"]
    
    # Update the session
    response = await authenticated_client.put(
        f"/api/v1/chat/sessions/{session_id}",
        json={"title": "Updated Title"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Title"
