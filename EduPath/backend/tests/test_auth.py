def test_register_login_and_current_user(client):
    registration = client.post("/api/auth/register", json={
        "name": "Ada Learner",
        "email": "ada@example.com",
        "password": "secure-password-123",
    })
    assert registration.status_code == 201
    token = registration.json()["access_token"]
    assert "hashed_password" not in registration.text

    login = client.post("/api/auth/login", json={
        "email": "ada@example.com",
        "password": "secure-password-123",
    })
    assert login.status_code == 200
    assert login.json()["user"]["email"] == "ada@example.com"

    current = client.get("/api/auth/me", headers={"Authorization": "Bearer " + token})
    assert current.status_code == 200
    assert current.json()["name"] == "Ada Learner"


def test_duplicate_registration_and_invalid_password_are_rejected(client):
    body = {"name": "Learner", "email": "learner@example.com", "password": "secure-password"}
    assert client.post("/api/auth/register", json=body).status_code == 201
    assert client.post("/api/auth/register", json=body).status_code == 409
    response = client.post("/api/auth/login", json={"email": body["email"], "password": "incorrect"})
    assert response.status_code == 401
