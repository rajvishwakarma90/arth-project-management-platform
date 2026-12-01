"""
API TESTS for authentication.

"API test" = we send a real HTTP request to an endpoint (through TestClient)
and check the status code + JSON that comes back.
"""


def test_register_success(client):
    response = client.post(
        "/api/auth/register", json={"name": "Rahul", "email": "Rahul@Test.com", "password": "Password1"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["data"]["email"] == "rahul@test.com"  # stored in lowercase
    assert "password" not in str(body)                # hash never returned


def test_register_duplicate_email_returns_409(client, create_user):
    create_user(email="dup@test.com")
    response = client.post("/api/auth/register", json={"name": "Again", "email": "dup@test.com", "password": "Password1"})
    assert response.status_code == 409


def test_register_weak_password_returns_422(client):
    response = client.post("/api/auth/register", json={"name": "Rahul", "email": "r@test.com", "password": "onlyletters"})
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "password"


def test_register_invalid_email_returns_422(client):
    response = client.post("/api/auth/register", json={"name": "Rahul", "email": "not-an-email", "password": "Password1"})
    assert response.status_code == 422


def test_login_success_returns_token(client, create_user):
    create_user(email="login@test.com", password="Password1")
    response = client.post("/api/auth/login", json={"email": "login@test.com", "password": "Password1"})
    assert response.status_code == 200
    assert response.json()["data"]["token_type"] == "bearer"
    assert response.json()["data"]["access_token"]


def test_login_wrong_password_returns_401(client, create_user):
    create_user(email="login@test.com", password="Password1")
    response = client.post("/api/auth/login", json={"email": "login@test.com", "password": "Wrong1234"})
    assert response.status_code == 401
    assert response.json()["message"] == "Invalid email or password"


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_invalid_token_returns_401(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer garbage.token.value"})
    assert response.status_code == 401


def test_me_returns_current_user(client, create_user):
    user_id, headers = create_user(email="me@test.com")
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["id"] == user_id


def test_token_cannot_be_used_after_logout(client, create_user):
    _, headers = create_user()
    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401
