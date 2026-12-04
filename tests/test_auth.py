def register(client, email="admin@example.com", password="password123"):
    return client.post("/auth/register", json={"email": email, "password": password})


def login(client, email="admin@example.com", password="password123"):
    return client.post("/auth/login", data={"username": email, "password": password})


def auth_header(client, email, password="password123"):
    token = login(client, email, password).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_register_success_first_user_is_admin(client):
    res = register(client)
    assert res.status_code == 201
    body = res.json()
    assert body["email"] == "admin@example.com"
    assert body["role"] == "admin"
    assert "password" not in body and "password_hash" not in body


def test_second_user_is_viewer(client):
    register(client)
    res = register(client, email="viewer@example.com")
    assert res.json()["role"] == "viewer"


def test_duplicate_email_rejected(client):
    register(client)
    assert register(client).status_code == 409


def test_short_password_rejected(client):
    assert register(client, password="short").status_code == 422


def test_login_returns_token(client):
    register(client)
    res = login(client)
    assert res.status_code == 200
    assert res.json()["token_type"] == "bearer"
    assert res.json()["access_token"]


def test_login_wrong_password_rejected(client):
    register(client)
    assert login(client, password="wrong-password").status_code == 401


def test_me_requires_token(client):
    assert client.get("/auth/me").status_code == 401


def test_me_returns_current_user(client):
    register(client)
    res = client.get("/auth/me", headers=auth_header(client, "admin@example.com"))
    assert res.status_code == 200
    assert res.json()["email"] == "admin@example.com"


def test_viewer_cannot_list_users(client):
    register(client)
    register(client, email="viewer@example.com")
    res = client.get("/admin/users", headers=auth_header(client, "viewer@example.com"))
    assert res.status_code == 403


def test_admin_can_list_users(client):
    register(client)
    register(client, email="viewer@example.com")
    res = client.get("/admin/users", headers=auth_header(client, "admin@example.com"))
    assert res.status_code == 200
    assert len(res.json()) == 2