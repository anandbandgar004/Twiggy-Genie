"""Phase 3 authentication, profile, and evaluation-token tests."""

import pytest
from core.authentication.jwt_service import authenticate_bearer_token, create_access_token
from core.exceptions.errors import AuthenticationError
from core.repositories.mongo import ensure_indexes, get_mongo_client
from django.conf import settings
from rest_framework.test import APIClient


@pytest.fixture(autouse=True)
def isolated_auth_db(monkeypatch):
    client = get_mongo_client()
    test_db_name = f"{settings.MONGODB_DATABASE}_phase3_test"
    client.drop_database(test_db_name)
    monkeypatch.setattr(settings, "MONGODB_DATABASE", test_db_name)
    ensure_indexes(client[test_db_name])
    yield client[test_db_name]
    client.drop_database(test_db_name)


def test_register_login_and_duplicate_email():
    client = APIClient()
    res = client.post(
        "/api/auth/register",
        {
            "name": "Anand",
            "email": "anand@example.com",
            "password": "securepassword123",
            "city": "Pune",
            "diet": "veg",
            "allergens": ["peanut"],
            "default_budget": 600,
        },
        format="json",
    )
    assert res.status_code == 201
    data = res.json()
    assert "token" in data
    assert data["user"]["email"] == "anand@example.com"
    assert data["user"]["diet"] == "veg"
    assert data["user"]["allergens"] == ["peanut"]
    assert "password_hash" not in data["user"]

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        {
            "name": "Anand 2",
            "email": "anand@example.com",
            "password": "anotherpassword",
            "city": "Pune",
        },
        format="json",
    )
    assert dup.status_code == 409

    # Login success
    login = client.post(
        "/api/auth/login",
        {"email": "anand@example.com", "password": "securepassword123"},
        format="json",
    )
    assert login.status_code == 200
    assert "token" in login.json()

    # Incorrect password rejected
    bad_login = client.post(
        "/api/auth/login",
        {"email": "anand@example.com", "password": "wrongpassword"},
        format="json",
    )
    assert bad_login.status_code == 401


def test_profile_retrieval_update_and_cross_user_isolation():
    client = APIClient()
    r1 = client.post(
        "/api/auth/register",
        {"name": "User A", "email": "a@example.com", "password": "password123", "city": "Mumbai"},
        format="json",
    )
    r2 = client.post(
        "/api/auth/register",
        {"name": "User B", "email": "b@example.com", "password": "password123", "city": "Delhi"},
        format="json",
    )
    token_a = r1.json()["token"]
    token_b = r2.json()["token"]

    # Unauthorized request rejected
    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    # User A gets own profile
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_a}")
    me_a = client.get("/api/auth/me")
    assert me_a.status_code == 200
    assert me_a.json()["user"]["email"] == "a@example.com"

    # User A updates diet, allergens, address, budget
    upd = client.patch(
        "/api/auth/me",
        {
            "diet": "Jain",
            "allergens": ["Dairy", "Peanut"],
            "address": "Bandra West, Mumbai",
            "default_budget": 800,
        },
        format="json",
    )
    assert upd.status_code == 200
    assert upd.json()["user"]["diet"] == "Jain"
    assert upd.json()["user"]["allergens"] == ["dairy", "peanut"]
    assert upd.json()["user"]["default_budget"] == 800.0

    # User B cannot see User A's data
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_b}")
    me_b = client.get("/api/auth/me")
    assert me_b.status_code == 200
    assert me_b.json()["user"]["email"] == "b@example.com"
    assert me_b.json()["user"]["diet"] == "veg"


def test_expired_and_invalid_jwt_rejected():
    client = APIClient()
    reg = client.post(
        "/api/auth/register",
        {"name": "JWT User", "email": "jwt@example.com", "password": "password123", "city": "Pune"},
        format="json",
    )
    user_id = reg.json()["user"]["id"]

    # Expired token
    expired_token = create_access_token(user_id, "jwt@example.com", expires_minutes=-5)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {expired_token}")
    assert client.get("/api/auth/me").status_code == 401

    # Invalid token
    client.credentials(HTTP_AUTHORIZATION="Bearer invalid.token.value")
    assert client.get("/api/auth/me").status_code == 401

    with pytest.raises(AuthenticationError):
        authenticate_bearer_token("Bearer invalid.token.value")


@pytest.mark.parametrize(
    "diet_input,expected_diet",
    [
        ("veg", "veg"),
        ("nonveg", "nonveg"),
        ("Jain", "Jain"),
        ("jain", "Jain"),
        ("eggetarian", "eggetarian"),
    ],
)
def test_eval_token_creation_and_persistence(diet_input, expected_diet):
    client = APIClient()
    res = client.post(
        "/api/eval/token",
        {
            "diet": diet_input,
            "allergens": ["peanut"],
            "city": "Pune",
            "budget": 500,
        },
        format="json",
    )
    assert res.status_code == 201
    token = res.json()["token"]
    assert isinstance(token, str) and len(token) > 20

    # Verify token authenticates and persists exact profile
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    user = me.json()["user"]
    assert user["diet"] == expected_diet
    assert user["allergens"] == ["peanut"]
    assert user["city"] == "Pune"
    assert user["default_budget"] == 500.0
    assert user["is_eval"] is True


def test_eval_token_rejects_invalid_diet():
    client = APIClient()
    res = client.post(
        "/api/eval/token",
        {"diet": "keto", "allergens": [], "city": "Pune", "budget": 500},
        format="json",
    )
    assert res.status_code == 400
