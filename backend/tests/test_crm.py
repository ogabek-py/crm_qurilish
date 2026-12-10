"""Run only against a migrated, isolated PostgreSQL test database (see README)."""

import asyncio
import os
import sys
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlmodel import Session

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from app.core.db import engine, sync_engine
from app.core.security import passwords
from app.main import app
from app.modules.catalog.models import Apartment, Company, Complex
from app.modules.users.models import User


@pytest.fixture
def accounts():
    assert os.environ.get("ENVIRONMENT") == "test", "Tests require ENVIRONMENT=test"
    suffix = uuid4().hex[:12]
    with Session(sync_engine()) as session:
        companies = [
            Company(slug=f"test-{suffix}-{n}", name=f"Test {n}") for n in range(2)
        ]
        session.add_all(companies)
        session.flush()
        complex_ = Complex(company_id=companies[0].id, name="Sinov majmuasi")
        session.add(complex_)
        session.flush()
        apartment = Apartment(
            company_id=companies[0].id,
            complex_id=complex_.id,
            number="A1",
            rooms=2,
            price_uzs=100000000,
        )
        session.add(apartment)
        users = [
            User(
                company_id=company.id,
                username=f"admin-{suffix}-{n}",
                role="admin",
                password_hash=passwords.hash("test-password-12345"),
            )
            for n, company in enumerate(companies)
        ]
        session.add_all(users)
        session.commit()
        return {
            "a": users[0].username,
            "b": users[1].username,
            "slug": companies[0].slug,
            "apartment": apartment.id,
            "seller": f"seller-{suffix}",
        }


def test_crm_auth_tenant_permissions_refresh_and_persistence(accounts):
    async def scenario():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as client:
            assert (await client.get("/ready")).status_code == 200
            assert (await client.get("/api/v1/crm/arizalar")).status_code == 401
            tokens = {}
            for key in ["a", "b"]:
                response = await client.post(
                    "/api/v1/auth/login",
                    data={"username": accounts[key], "password": "test-password-12345"},
                )
                assert response.status_code == 200
                assert response.headers["Cache-Control"] == "no-store"
                tokens[key] = response.json()
            headers = {"Authorization": "Bearer " + tokens["a"]["access_token"]}
            other = {"Authorization": "Bearer " + tokens["b"]["access_token"]}
            me = await client.get("/api/v1/auth/me", headers=headers)
            assert me.status_code == 200 and me.json()["role"] == "admin"
            data = {
                "apartment_id": accounts["apartment"],
                "full_name": "Test User",
                "phone": "+998901234567",
                "consent": True,
            }
            response = await client.post(
                f"/api/v1/companies/{accounts['slug']}/arizalar", json=data
            )
            assert response.status_code == 201, response.text
            lead_id = response.json()["id"]
            path = f"/api/v1/crm/arizalar/{lead_id}"
            assert (await client.get(path, headers=other)).status_code == 404
            lead = (await client.get(path, headers=headers)).json()
            response = await client.patch(
                path + "/stage",
                headers=headers,
                json={"stage": "contacted", "expected_version": lead["version"]},
            )
            assert response.status_code == 200
            assert (
                await client.patch(
                    path + "/stage",
                    headers=headers,
                    json={"stage": "viewing", "expected_version": lead["version"]},
                )
            ).status_code == 409
            response = await client.post(
                "/api/v1/crm/users",
                headers=headers,
                json={
                    "username": accounts["seller"],
                    "password": "test-password-12345",
                    "role": "viewer",
                },
            )
            assert response.status_code == 201
            user_id = response.json()["id"]
            viewer = (
                await client.post(
                    "/api/v1/auth/login",
                    data={
                        "username": accounts["seller"],
                        "password": "test-password-12345",
                    },
                )
            ).json()
            viewer_headers = {"Authorization": "Bearer " + viewer["access_token"]}
            assert (
                await client.get("/api/v1/crm/users", headers=viewer_headers)
            ).status_code == 403
            assert (
                await client.patch(
                    path + "/stage",
                    headers=viewer_headers,
                    json={"stage": "viewing", "expected_version": 2},
                )
            ).status_code == 403
            assert (
                await client.post(
                    f"/api/v1/crm/users/{user_id}/deactivate", headers=headers
                )
            ).status_code == 204
            assert (
                await client.get("/api/v1/auth/me", headers=viewer_headers)
            ).status_code == 401
            old = tokens["a"]["refresh_token"]
            rotated = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": old}
            )
            assert rotated.status_code == 200
            assert (
                await client.post("/api/v1/auth/refresh", json={"refresh_token": old})
            ).status_code == 401
            assert (
                await client.post(
                    "/api/v1/auth/refresh",
                    json={"refresh_token": rotated.json()["refresh_token"]},
                )
            ).status_code == 401
            # A fresh DB pool/request still sees the committed record.
            await engine().dispose()
            assert (await client.get(path, headers=headers)).json()[
                "stage"
            ] == "contacted"
            assert (
                await client.post("/api/v1/auth/logout-all", headers=headers)
            ).status_code == 204
            assert (
                await client.get("/api/v1/auth/me", headers=headers)
            ).status_code == 401
            assert (
                await client.get(
                    f"/api/v1/companies/{accounts['slug']}/kvartiralar?rooms=0"
                )
            ).status_code == 422
            assert (
                await client.post(
                    "/api/v1/auth/login",
                    data={"username": accounts["a"], "password": "wrong"},
                )
            ).status_code == 401
        await engine().dispose()

    asyncio.run(scenario())


def test_lead_context_notes_idempotency_and_dashboard(accounts):
    async def scenario():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as client:
            tokens = {}
            for key in ["a", "b"]:
                response = await client.post(
                    "/api/v1/auth/login",
                    data={
                        "username": accounts[key],
                        "password": "test-password-12345",
                    },
                )
                assert response.status_code == 200
                tokens[key] = response.json()
            headers = {"Authorization": "Bearer " + tokens["a"]["access_token"]}
            other = {"Authorization": "Bearer " + tokens["b"]["access_token"]}
            payload = {
                "apartment_id": accounts["apartment"],
                "full_name": "Idempotent User",
                "phone": "+998901112233",
                "consent": True,
                "request_key": "test-request-key-0001",
            }
            first = await client.post(
                f"/api/v1/companies/{accounts['slug']}/arizalar", json=payload
            )
            second = await client.post(
                f"/api/v1/companies/{accounts['slug']}/arizalar", json=payload
            )
            assert first.status_code == 201 and second.status_code == 201
            assert first.json()["id"] == second.json()["id"]
            lead_id = first.json()["id"]

            detail = await client.get(
                f"/api/v1/crm/arizalar/{lead_id}", headers=headers
            )
            assert detail.status_code == 200
            body = detail.json()
            assert body["apartment_number"] == "A1"
            assert body["complex_name"] == "Sinov majmuasi"
            assert body["consent_at"]

            note = await client.post(
                f"/api/v1/crm/arizalar/{lead_id}/izohlar",
                headers=headers,
                json={"kind": "call", "body": "  Mijoz bilan   gaplashdik  "},
            )
            assert note.status_code == 201
            assert note.json()["body"] == "Mijoz bilan gaplashdik"
            assert (
                await client.get(
                    f"/api/v1/crm/arizalar/{lead_id}/izohlar", headers=other
                )
            ).status_code == 404
            listed = await client.get(
                f"/api/v1/crm/arizalar/{lead_id}/izohlar", headers=headers
            )
            assert listed.status_code == 200 and listed.json()[0]["kind"] == "call"

            dashboard = await client.get(
                "/api/v1/crm/dashboard?days=7", headers=headers
            )
            assert dashboard.status_code == 200
            stats = dashboard.json()
            assert stats["period_days"] == 7 and len(stats["daily"]) == 7
            assert stats["leads_total"] >= 1
            assert (
                sum(item["count"] for item in stats["stages"]) == stats["leads_total"]
            )
            assert stats["apartments"]["total"] >= 1

            assert (
                await client.get("/api/v1/crm/dashboard?days=7", headers=other)
            ).json()["leads_total"] == 0
        await engine().dispose()

    asyncio.run(scenario())


def test_runtime_role_cannot_create_tables():
    async def scenario():
        with pytest.raises(DBAPIError):
            async with engine().begin() as connection:
                await connection.execute(
                    text("CREATE TABLE forbidden_table (id integer)")
                )
        await engine().dispose()

    asyncio.run(scenario())


def test_health_and_readiness_failure_hide_details(monkeypatch):
    class Broken:
        def connect(self):
            raise OSError("sensitive-db-password-must-never-escape")

    monkeypatch.setattr("app.main.engine", lambda: Broken())

    async def scenario():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as client:
            assert (await client.get("/health")).status_code == 200
            response = await client.get("/ready")
            assert response.status_code == 503
            assert "sensitive" not in response.text

    asyncio.run(scenario())
