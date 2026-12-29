import pytest

from app import create_app
from models import db


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "JWT_SECRET_KEY": "test-secret-key-for-automated-tests-2026",
        "SECRET_KEY": "test-secret-key-for-automated-tests-2026",
    })

    with app.test_client() as client:
        yield client

    with app.app_context():
        db.drop_all()


def register(client, email="test@example.com"):
    response = client.post(
        "/api/register",
        json={
            "name": "Test User",
            "email": email,
            "password": "password123",
        },
    )

    return response


def login(client, email="test@example.com"):
    return client.post(
        "/api/login",
        json={
            "email": email,
            "password": "password123",
        },
    )


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_user_registration(client):
    response = register(client)

    assert response.status_code == 201
    assert "token" in response.json


def test_duplicate_registration(client):
    register(client)

    response = register(client)

    assert response.status_code == 409


def test_user_login(client):
    register(client)

    response = login(client)

    assert response.status_code == 200
    assert "token" in response.json


def test_invalid_login(client):
    register(client)

    response = client.post(
        "/api/login",
        json={
            "email": "test@example.com",
            "password": "wrongpassword",
        },
    )

    assert response.status_code == 401


def test_invalid_registration(client):
    response = client.post(
        "/api/register",
        json={
            "email": "invalid-email",
            "password": "123",
        },
    )

    assert response.status_code == 400


def test_review_creation(client):
    token = register(client).json["token"]

    response = client.post(
        "/api/reviews",
        data={
            "project_name": "Test Project",
            "filename": "test.py",
            "code": "eval(input())\n",
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 201
    assert response.json["name"] == "Test Project"
    assert response.json["findings"]


def test_review_history(client):
    token = register(client).json["token"]

    client.post(
        "/api/reviews",
        data={
            "project_name": "History Project",
            "code": "print('Hello')",
        },
        headers=auth_headers(token),
    )

    response = client.get(
        "/api/reviews",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json) == 1
    assert response.json[0]["name"] == "History Project"


def test_review_search(client):
    token = register(client).json["token"]

    client.post(
        "/api/reviews",
        data={
            "project_name": "Alpha Project",
            "code": "print('Alpha')",
        },
        headers=auth_headers(token),
    )

    response = client.get(
        "/api/reviews?q=Alpha",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json) == 1


def test_review_details(client):
    token = register(client).json["token"]

    created = client.post(
        "/api/reviews",
        data={"code": "print('Hello')"},
        headers=auth_headers(token),
    )

    review_id = created.json["id"]

    response = client.get(
        f"/api/reviews/{review_id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert "findings" in response.json
    assert "details" in response.json


def test_markdown_export(client):
    token = register(client).json["token"]

    created = client.post(
        "/api/reviews",
        data={
            "project_name": "Export Project",
            "code": "print('Hello')",
        },
        headers=auth_headers(token),
    )

    review_id = created.json["id"]

    response = client.get(
        f"/api/reviews/{review_id}/export",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert "Export Project" in response.text


def test_review_deletion(client):
    token = register(client).json["token"]

    created = client.post(
        "/api/reviews",
        data={"code": "print('Hello')"},
        headers=auth_headers(token),
    )

    review_id = created.json["id"]

    response = client.delete(
        f"/api/reviews/{review_id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 204


def test_authentication_required(client):
    response = client.get("/api/reviews")

    assert response.status_code == 401


def test_user_cannot_access_another_users_review(client):
    first_token = register(
        client, "first@example.com"
    ).json["token"]

    second_token = register(
        client, "second@example.com"
    ).json["token"]

    created = client.post(
        "/api/reviews",
        data={"code": "print('Private review')"},
        headers=auth_headers(first_token),
    )

    review_id = created.json["id"]

    response = client.get(
        f"/api/reviews/{review_id}",
        headers=auth_headers(second_token),
    )

    assert response.status_code == 404

def test_html_export(client):
    token = register(client).json["token"]

    created = client.post(
        "/api/reviews",
        data={
            "project_name": "HTML Export Test",
            "filename": "test.py",
            "code": "eval(input())",
        },
        headers=auth_headers(token),
    )

    review_id = created.json["id"]

    response = client.get(
        f"/api/reviews/{review_id}/export/html",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.mimetype == "text/html"
    assert "HTML Export Test" in response.text


def test_pdf_export(client):
    token = register(client).json["token"]

    created = client.post(
        "/api/reviews",
        data={
            "project_name": "PDF Export Test",
            "filename": "test.py",
            "code": "print('Hello World')",
        },
        headers=auth_headers(token),
    )

    review_id = created.json["id"]

    response = client.get(
        f"/api/reviews/{review_id}/export/pdf",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert response.data.startswith(b"%PDF")    