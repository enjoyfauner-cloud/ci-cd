import pytest
from fastapi.testclient import TestClient
from app.main import app, users_db


@pytest.fixture(autouse=True)
def clean_db():
    """Очищаем хранилище перед каждым тестом, чтобы тесты не влияли друг на друга."""
    users_db.clear()
    yield
    users_db.clear()


@pytest.fixture
def client():
    """Тестовый клиент FastAPI (не поднимает реальный сервер)."""
    return TestClient(app)


# ============ Успешная регистрация ============

def test_register_success(client):
    response = client.post(
        "/api/register",
        json={"username": "alice", "email": "alice@mail.com", "password": "secret123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["message"] == "Регистрация успешна!"
    assert body["user"] == "alice"


def test_register_saves_user_to_db(client):
    client.post(
        "/api/register",
        json={"username": "bob", "email": "bob@mail.com", "password": "secret123"},
    )
    assert "bob" in users_db
    assert users_db["bob"]["email"] == "bob@mail.com"


# ============ Дубликаты ============

def test_register_duplicate_username(client):
    payload = {"username": "alice", "email": "alice@mail.com", "password": "secret123"}
    first = client.post("/api/register", json=payload)
    assert first.status_code == 201

    # Меняем email, но username тот же
    payload["email"] = "another@mail.com"
    second = client.post("/api/register", json=payload)
    assert second.status_code == 400
    assert "именем" in second.json()["detail"]


def test_register_duplicate_email(client):
    client.post(
        "/api/register",
        json={"username": "alice", "email": "shared@mail.com", "password": "secret123"},
    )
    response = client.post(
        "/api/register",
        json={"username": "bob", "email": "shared@mail.com", "password": "secret123"},
    )
    assert response.status_code == 400
    assert "email" in response.json()["detail"]


# ============ Валидация ============

@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"email": "a@mail.com", "password": "secret123"}, id="no-username"),
        pytest.param({"username": "x", "password": "secret123"}, id="no-email"),
        pytest.param({"username": "x", "email": "a@mail.com"}, id="no-password"),
    ],
)
def test_register_missing_fields(client, payload):
    response = client.post("/api/register", json=payload)
    assert response.status_code == 422  # ошибка валидации Pydantic


@pytest.mark.parametrize(
    "email",
    [
        pytest.param("not-an-email", id="no-at"),
        pytest.param("user@", id="no-domain"),
        pytest.param("user@domain", id="no-tld"),
        pytest.param("", id="empty"),
    ],
)
def test_register_invalid_email(client, email):
    response = client.post(
        "/api/register",
        json={"username": "alice", "email": email, "password": "secret123"},
    )
    assert response.status_code == 422


def test_register_empty_password_is_accepted_by_backend(client):
    """Бэкенд не проверяет длину пароля — это делает только фронтенд.
    Тест фиксирует текущее поведение, чтобы изменение было осознанным."""
    response = client.post(
        "/api/register",
        json={"username": "alice", "email": "a@mail.com", "password": ""},
    )
    assert response.status_code == 201


# ============ Граничные случаи ============

def test_two_different_users_can_register(client):
    r1 = client.post(
        "/api/register",
        json={"username": "alice", "email": "alice@mail.com", "password": "pass1"},
    )
    r2 = client.post(
        "/api/register",
        json={"username": "bob", "email": "bob@mail.com", "password": "pass2"},
    )
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert len(users_db) == 2