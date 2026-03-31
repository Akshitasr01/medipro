"""Tests for the auth service (JWT tokens, password hashing)."""

from app.services.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hashing():
    password = "secure_password_123"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong_password", hashed) is False


def test_access_token_creation_and_decode():
    token = create_access_token("user123", "patient")
    payload = decode_token(token)

    assert payload is not None
    assert payload["sub"] == "user123"
    assert payload["role"] == "patient"
    assert payload["type"] == "access"


def test_refresh_token_creation_and_decode():
    token = create_refresh_token("user456")
    payload = decode_token(token)

    assert payload is not None
    assert payload["sub"] == "user456"
    assert payload["type"] == "refresh"


def test_decode_invalid_token():
    result = decode_token("invalid.token.here")
    assert result is None


def test_decode_empty_token():
    result = decode_token("")
    assert result is None
