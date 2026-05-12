"""Tests for /api/v1/auth endpoints."""
import pytest


def test_register_success(client):
    resp = client.post("/api/v1/auth/register", json={"username": "newuser1", "password": "pass1234"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert "access_token" in data["data"]
    assert data["data"]["username"] == "newuser1"


def test_register_duplicate(client):
    client.post("/api/v1/auth/register", json={"username": "dupuser", "password": "pass1234"})
    resp = client.post("/api/v1/auth/register", json={"username": "dupuser", "password": "pass1234"})
    assert resp.status_code == 400


def test_login_success(client):
    client.post("/api/v1/auth/register", json={"username": "loginuser", "password": "pass1234"})
    resp = client.post("/api/v1/auth/login", data={"username": "loginuser", "password": "pass1234"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert "access_token" in data["data"]


def test_login_wrong_password(client):
    client.post("/api/v1/auth/register", json={"username": "wrongpassuser", "password": "correct"})
    resp = client.post("/api/v1/auth/login", data={"username": "wrongpassuser", "password": "wrong"})
    assert resp.status_code == 401


def test_me_authenticated(client, auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert data["data"]["username"] == "testuser"


def test_me_unauthenticated(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_refresh_token(client, auth_headers):
    resp = client.post("/api/v1/auth/refresh", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert "access_token" in data["data"]
