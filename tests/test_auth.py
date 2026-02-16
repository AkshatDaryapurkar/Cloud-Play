import pytest
from httpx import AsyncClient

@pytest.mark.async_io
async def test_register_user(client: AsyncClient):
    response = await client.post(
        "/api/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "strongpassword123",
            "display_name": "Test User"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "testuser"
    assert "access_token" in data

@pytest.mark.async_io
async def test_login_user(client: AsyncClient):
    # First register
    await client.post(
        "/api/auth/register",
        json={
            "username": "loginuser",
            "email": "login@example.com",
            "password": "loginpass123"
        }
    )
    
    # Then login
    response = await client.post(
        "/api/auth/login",
        json={
            "username": "loginuser",
            "password": "loginpass123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["username"] == "loginuser"

@pytest.mark.async_io
async def test_get_profile(client: AsyncClient):
    # Register and login to get token
    reg = await client.post(
        "/api/auth/register",
        json={"username": "profileuser", "email": "p@e.com", "password": "pass"}
    )
    token = reg.json()["access_token"]
    
    response = await client.get(
        "/api/auth/profile",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["username"] == "profileuser"
