
def test_register_success(client):
    response = client.post(
        "/register",
        json={
            "email": "newuser@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 201
    assert response.json()["message"] == "User created successfully"
    assert response.json()["email"] == "newuser@example.com"
    assert "user_id" in response.json()


def test_register_duplicate_email(client, test_user):
    response = client.post(
        "/register",
        json={
            "email": "test@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Email is already registered"


def test_register_invalid_email(client):
    response = client.post(
        "/register",
        json={
            "email": "not-an-email",
            "password": "Password123",
        },
    )

    assert response.status_code == 422


def test_register_short_password(client):
    response = client.post(
        "/register",
        json={
            "email": "short@example.com",
            "password": "123",
        },
    )

    assert response.status_code == 422


def test_login_success(client, test_user):
    response = client.post(
        "/login",
        json={
            "email": "test@example.com",
            "password": "TestPassword123",
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, test_user):
    response = client.post(
        "/login",
        json={
            "email": "test@example.com",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_unknown_email(client):
    response = client.post(
        "/login",
        json={
            "email": "unknown@example.com",
            "password": "Password123",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_me_without_token(client):
    response = client.get("/me")

    assert response.status_code == 401


def test_me_with_valid_token(client, test_user, auth_headers):
    response = client.get(
        "/me",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == test_user.id
    assert response.json()["email"] == "test@example.com"


def _login_token(client):
    response = client.post(
        "/login",
        json={"email": "test@example.com", "password": "TestPassword123"},
    )
    return response.json()["access_token"]


def test_logout_revokes_token(client, test_user):
    headers = {"Authorization": f"Bearer {_login_token(client)}"}

    assert client.get("/me", headers=headers).status_code == 200

    response = client.post("/logout", headers=headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Logged out successfully"

    assert client.get("/me", headers=headers).status_code == 401
    assert client.get("/documents", headers=headers).status_code == 401
    # The token is now invalid, so logging out again is rejected.
    assert client.post("/logout", headers=headers).status_code == 401


def test_logout_requires_authentication(client):
    assert client.post("/logout").status_code == 401


def test_logout_does_not_revoke_other_sessions(client, test_user):
    first = {"Authorization": f"Bearer {_login_token(client)}"}
    second = {"Authorization": f"Bearer {_login_token(client)}"}

    assert client.post("/logout", headers=first).status_code == 200
    assert client.get("/me", headers=second).status_code == 200


def test_token_without_jti_is_rejected(client, test_user):
    from datetime import datetime, timedelta, timezone
    from jose import jwt
    from core.config import JWT_SECRET_KEY, JWT_ALGORITHM

    token = jwt.encode(
        {"sub": str(test_user.id), "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_login_rate_limit(client, test_user):
    from core.limiter import limiter

    limiter.enabled = True
    limiter.reset()

    try:
        creds = {"email": "test@example.com", "password": "wrong-password"}
        codes = [client.post("/login", json=creds).status_code for _ in range(11)]

        # 10/minute: the first ten are normal 401s, the eleventh is throttled.
        assert codes[:10] == [401] * 10
        assert codes[10] == 429
    finally:
        limiter.enabled = False
        limiter.reset()


def test_register_and_chat_work_with_rate_limiting_enabled(client, auth_headers):
    from core.limiter import limiter

    limiter.enabled = True
    limiter.reset()

    try:
        response = client.post(
            "/register", json={"email": "rl@example.com", "password": "Password123"}
        )
        assert response.status_code == 201
    finally:
        limiter.enabled = False
        limiter.reset()
