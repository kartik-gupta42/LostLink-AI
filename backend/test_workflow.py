import json
import os
import secrets
from datetime import date

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

os.environ.update(JWT_SECRET=secrets.token_hex(32), DATABASE_URL="sqlite://",
                  MATCH_ENGINE="local", WEB_URL="http://localhost:5177")
from main import app
from access import AccessBase
from db import database
from models import Base, User
from organizations_schema import OrgBase, Member, Organization, Place, seed

password = secrets.token_urlsafe(16)


@pytest.fixture(autouse=True)
def isolated(tmp_path):
    from limits import throttle
    throttle.groups.clear()
    url = os.getenv("TEST_DATABASE_URL")
    schema = "test_" + secrets.token_hex(8)
    if url:
        root = create_engine(url)
        with root.begin() as conn:
            conn.execute(text(f"CREATE SCHEMA {schema}"))
        engine = create_engine(url, connect_args={"options": f"-csearch_path={schema},public"})
    else:
        engine = create_engine(f"sqlite:///{tmp_path}/test.db")
    factory = sessionmaker(engine, expire_on_commit=False)
    Organization.__table__.create(engine)
    # Bind the reports FK to this test schema before public.places can resolve.
    Place.__table__.create(engine)
    Base.metadata.create_all(engine, checkfirst=False)
    OrgBase.metadata.create_all(engine, tables=[t for t in OrgBase.metadata.sorted_tables if t not in (Organization.__table__, Place.__table__)], checkfirst=False)
    with engine.begin() as connection:
        seed(connection, "Demo")
    AccessBase.metadata.create_all(engine, checkfirst=False)

    def override():
        with factory() as session:
            yield session
    app.dependency_overrides[database] = override
    yield factory
    app.dependency_overrides.clear()
    engine.dispose()
    if url:
        with root.begin() as conn:
            conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
        root.dispose()


def account(name, factory=None):
    client = TestClient(app, headers={"X-LostLink": "1"})
    res = client.post("/api/register", json=dict(name=name, email=name+"@campus.test", password=password))
    assert res.status_code == 201, res.text
    if factory:
        with factory.begin() as db:
            db.get(Member, (2, res.json()["id"])).role = "admin"
    return client


def report(client, kind, photo=True):
    data = dict(kind=kind, title="Black wallet", category="Wallet", day=str(date.today()),
                location="Library", description="Small black leather wallet", secret="Gold ring inside")
    img = cv2.imencode(".png", np.zeros((64, 64, 3), np.uint8))[1].tobytes()
    res = client.post("/api/reports", data={"details": json.dumps(data)},
                      files={"photo": ("wallet.png", img)} if photo else None)
    assert res.status_code == 201, res.text
    assert "secret" not in res.json()
    return res.json()["id"]


def test_auth():
    assert TestClient(app).post("/api/login").status_code == 403
    client = account("Alice")
    assert client.get("/api/analytics").status_code == 403
    client.post("/api/logout")
    assert client.get("/api/reports").status_code == 401
    data = dict(email="alice@campus.test", password=password)
    assert client.post("/api/login", json=data).status_code == 200
    assert client.post("/api/login", json={**data, "password": password+"x"}).status_code == 401
    assert client.post("/api/register", json=dict(**data, name="Alice")).status_code == 409


def test_recovery(isolated):
    owner, finder, other, admin = account("owner"), account("finder"), account("other"), account("admin", isolated)
    lost, found = report(owner, "lost"), report(finder, "found")
    assert owner.get(f"/api/reports/{found}/photo").headers["content-type"] == "image/jpeg"
    path = f"/api/reports/{lost}/matches"
    assert finder.get(path).status_code == 404
    match = owner.get(path).json()[0]
    assert match["score"] == 100 and match["id"] == found and match["reasons"]["image"] == 100
    proof = dict(found=found, evidence="There is a gold ring inside")
    assert finder.post("/api/claims", json=proof).status_code == 403
    assert other.post("/api/claims", json=dict(**proof, lost=lost)).status_code == 403
    cid = owner.post("/api/claims", json=dict(**proof, lost=lost)).json()["id"]
    assert owner.post("/api/claims", json=proof).status_code == 409
    assert finder.get("/api/claims").json() == []
    assert admin.get("/api/claims").json()[0]["check"] == "Gold ring inside"
    assert other.post("/api/claims", json=proof).status_code == 201
    url = f"/api/claims/{cid}/decision"
    def decide(action, who=admin):
        return who.post(url, json=dict(action=action, note="Checked in person"))
    assert decide("approve", owner).status_code == 403
    assert decide("handover").status_code == 409
    assert decide("approve").json()["status"] == "approved"
    assert other.get("/api/claims").json()[0]["status"] == "rejected"
    assert decide("handover").json()["status"] == "completed"
    assert decide("handover").status_code == 409
    assert admin.get("/api/analytics").json()["claims"]["completed"] == 1
    assert owner.get("/api/reports").json()[0]["status"] == "recovered"
    owner.post("/api/notices/read")
    assert all(n["seen"] for n in owner.get("/api/notices").json())


def test_qr():
    owner, visitor = account("owner"), account("guest")
    pid = owner.post("/api/passports", json={"label":"Keys"}).json()["id"]
    url = f"/api/passports/{pid}"
    assert visitor.delete(url).status_code == 404
    img = cv2.imdecode(np.frombuffer(owner.get(url+"/qr").content, np.uint8), 0)
    link = cv2.QRCodeDetector().detectAndDecode(img)[0]
    assert link.startswith("http://localhost:5177/return/")
    visitor.post("/api/logout")
    path = "/api" + link.split("5177")[1]
    assert visitor.post(path, json={"location":"Gate 2"}).json() == {"ok":True}
    assert visitor.post(path, json={"location":"Gate 2"}).status_code == 429
    assert "Gate 2" in owner.get("/api/notices").json()[0]["message"]
    owner.delete(url)
    assert visitor.post(path, json={"location":"Gate 2"}).status_code == 404


def test_missing_image_and_rejection(isolated):
    owner, finder, admin = account("owner"), account("finder"), account("admin", isolated)
    lost, found = report(owner, "lost", False), report(finder, "found")
    assert "image" not in owner.get(f"/api/reports/{lost}/matches").json()[0]["reasons"]
    cid = owner.post("/api/claims", json=dict(found=found, evidence="Incorrect evidence")).json()["id"]
    result = admin.post(f"/api/claims/{cid}/decision", json=dict(action="reject", note="Details differ"))
    assert result.json()["status"] == "rejected"
    assert all(r["status"] == "open" for r in finder.get("/api/reports").json())





def test_validation_and_privacy(isolated):
    owner = account("owner")
    finder = account("finder", isolated)
    data = dict(kind="found", title="Scarf", category="Clothes", description="Green wool",
                location="Hall", day=str(date.today()), secret="Blue stitching")
    assert finder.post("/api/reports", data={"details":json.dumps(data)},
                       files={"photo":("fake.png", b"invalid")}).status_code == 422
    assert finder.post("/api/reports", data={"details":json.dumps(dict(**data, lat=200))}).status_code == 422
    found = report(finder, "found")
    cid = owner.post("/api/claims", json=dict(found=found, evidence="Hidden red pocket")).json()["id"]
    assert "evidence" not in finder.get("/api/claims").json()[0]
    assert finder.post(f"/api/claims/{cid}/decision",
                       json=dict(action="approve", note="Attempt to self-review")).status_code == 403


def test_location_ranking_and_fallback(monkeypatch):
    owner, finder = account("owner"), account("finder")
    lost = report(owner, "lost", False)
    near = report(finder, "found", False)
    data = dict(kind="found", title="Purple umbrella", category="Other", description="Bright violet",
                location="East gate", day=str(date.today()), secret="Bent handle")
    assert finder.post("/api/reports", data={"details":json.dumps(data)}).status_code == 201
    url = f"/api/reports/{lost}/matches"
    rows = owner.get(url).json()
    assert rows[0]["id"] == near and rows[0]["score"] > rows[1]["score"]
    monkeypatch.setenv("PGVECTOR", "off")
    assert owner.get(url).json() == rows


@pytest.mark.skipif(os.getenv("TEST_MODELS") != "1", reason="Requires cached model weights")
def test_semantic_models(monkeypatch, isolated):
    from models import Report
    from reindex import reindex
    from matching import models

    owner, finder = account("owner"), account("finder")
    lost = report(owner, "lost")
    with isolated() as db:
        before = db.get(Report, lost)
        assert before.features["mode"] == "local"
        fields = {c.name: getattr(before, c.name) for c in Report.__table__.columns
                  if c.name != "features"}

    monkeypatch.setenv("MATCH_ENGINE", "semantic")
    with TestClient(app) as runtime:
        status = runtime.get("/api/health").json()["matching"]
        assert status["engine"] == "semantic"
        assert status["text"]["dimensions"] == 384
        assert status["image"]["dimensions"] == 512
        with isolated.begin() as db:
            assert reindex(db) == 1
        found = report(finder, "found")
        missing = report(finder, "found", False)
        with isolated() as db:
            original = db.get(Report, lost)
            assert all(getattr(original, k) == v for k, v in fields.items())
            for rid in (lost, found, missing):
                features = db.get(Report, rid).features
                assert features["mode"] == "semantic"
                assert len(features["text"]) == 384
                assert np.isclose(np.linalg.norm(features["text"]), 1)
                if rid == missing:
                    assert features["image"] is None
                else:
                    assert len(features["image"]) == 512
                    assert np.isclose(np.linalg.norm(features["image"]), 1)
        rows = {row["id"]: row for row in owner.get(f"/api/reports/{lost}/matches").json()}
        assert rows[found]["engine"] == "semantic"
        assert rows[found]["reasons"] == dict(text=100, image=100, date=100, location=100)
        assert rows[found]["score"] == rows[missing]["score"] == 100
        assert "image" not in rows[missing]["reasons"]
        assert "Photo comparison unavailable" in rows[missing]["explanation"]
        assert all("secret" not in row and "features" not in row for row in rows.values())
        assert all(a is b for a, b in zip(models(), models()))

        from datetime import timedelta
        from matching import vector_available
        from models import Claim
        with isolated() as db:
            if os.getenv("TEST_DATABASE_URL"):
                assert vector_available(db)
            assert db.query(Claim).count() == 0
        old = dict(kind="found", title="Black wallet", category="Wallet",
                   day=str(date.today() - timedelta(days=3)), location="Library",
                   description="Small black leather wallet", secret="Gold ring inside")
        notices = owner.get("/api/notices").json()
        assert len(notices) == 2
        response = finder.post("/api/reports", data={"details": json.dumps(old)})
        assert response.status_code == 201
        earlier = response.json()["id"]
        assert owner.get("/api/notices").json() == notices
        url = f"/api/reports/{lost}/matches"
        ranked = owner.get(url).json()
        assert [r["id"] for r in ranked] == [found, missing, earlier]
        assert ranked[-1]["manual_review_only"] and ranked[-1]["score"] >= 55
        monkeypatch.setenv("PGVECTOR", "off")
        assert owner.get(url).json() == ranked
        old.pop("description")
        assert finder.post("/api/reports", data={"details": json.dumps(old)}).status_code == 422
        with isolated() as db:
            assert db.query(Claim).count() == 0


def test_reindex_failure_rolls_back(isolated, monkeypatch):
    import reindex
    from models import Report

    client = account("rollback")
    ids = [report(client, "lost"), report(client, "found")]
    with isolated() as db:
        before = [db.get(Report, rid).features for rid in ids]

    def fail_second(item):
        if item.id == ids[1]:
            raise ValueError("test indexing failure")
        return {"mode": "incomplete"}

    monkeypatch.setattr(reindex, "encode", fail_second)
    with pytest.raises(ValueError, match="test indexing failure"):
        with isolated.begin() as db:
            reindex.reindex(db)
    with isolated() as db:
        assert [db.get(Report, rid).features for rid in ids] == before


def test_report_edits_and_withdrawal():
    owner, other = account("owner"), account("other")
    rid = report(owner, "lost")
    report(other, "found")
    url = f"/api/reports/{rid}"
    assert other.get(url+"/edit").status_code == 404
    original = owner.get(url+"/edit").json()
    data = {k:original[k] for k in ("title", "category", "location", "description", "secret", "day", "kind")}
    assert data["secret"] == "Gold ring inside"
    assert owner.get(url+"/matches").json()[0]["score"] == 100
    data.update(title="White earbuds", category="Electronics", description="Blue charging case")
    form = {"details":json.dumps(data), "remove_photo":"true"}
    assert other.put(url, data=form).status_code == 404
    result = owner.put(url, data=form).json()
    assert result["title"] == data["title"] and "secret" not in result and result["photo"] is None
    assert owner.get(url+"/matches").json()[0]["score"] < 100
    assert other.post(url+"/withdraw").status_code == 404
    assert owner.post(url+"/withdraw").json()["status"] == "withdrawn"
    assert owner.put(url, data=form).status_code == 409
    assert owner.get(url+"/matches").status_code == 404
    assert not any(r["id"] == rid for r in other.get("/api/reports").json())


def test_pending_claim_protects_both_reports():
    owner, finder = account("owner"), account("finder")
    lost, found = report(owner, "lost"), report(finder, "found")
    proof = dict(found=found, lost=lost, evidence="Gold ring inside")
    assert owner.post("/api/claims", json=proof).status_code == 201
    for client, rid in [(owner,lost),(finder,found)]:
        assert client.get(f"/api/reports/{rid}/edit").status_code == 409
        assert client.post(f"/api/reports/{rid}/withdraw").status_code == 409


def test_profile_and_session_revocation():
    first = account("student")
    second = TestClient(app, headers={"X-LostLink":"1"})
    credentials = dict(email="student@campus.test", password=password)
    assert second.post("/api/login", json=credentials).status_code == 200
    assert first.patch("/api/me", json={"name":"New Name", "admin":True}).status_code == 422
    assert first.patch("/api/me", json={"name":"New Name"}).json()["name"] == "New Name"
    old = first.cookies.get("session")
    assert first.post("/api/logout").status_code == 200
    assert first.get("/api/me", headers={"Cookie":"session="+old}).status_code == 401
    assert second.get("/api/me").json()["name"] == "New Name"
    assert first.post("/api/login", json=credentials).status_code == 200
    new = secrets.token_urlsafe(20)
    assert first.post("/api/me/password", json=dict(current=new, password=new)).status_code == 403
    assert first.post("/api/me/password", json=dict(current=password, password=new)).status_code == 200
    assert second.get("/api/me").status_code == 401
    assert first.get("/api/me").status_code == 200
    assert second.post("/api/login", json=credentials).status_code == 401
    credentials["password"] = new
    assert second.post("/api/login", json=credentials).status_code == 200
    assert first.post("/api/me/sign-out-all").status_code == 200
    assert all(c.get("/api/me").status_code == 401 for c in (first,second))

def test_session_expiry_and_private_validation(isolated):
    from access import LoginSession
    from datetime import datetime,timezone,timedelta
    client = account("Expiry")
    invalid=client.post("/api/login",json=dict(email="expiry@campus.test",password="private"))
    assert invalid.status_code==422 and "private" not in invalid.text
    with isolated.begin() as db:
        db.query(LoginSession).update({LoginSession.expires:datetime.now(timezone.utc)-timedelta(minutes=1)})
    assert client.get("/api/me").status_code==401


def test_streamed_limit():
    from main import BODY_LIMIT
    client = TestClient(app,headers={"X-LostLink":"1","Content-Type":"application/json"})
    response=client.post("/api/login",content=iter([b" " * BODY_LIMIT,b"{}"]))
    assert response.status_code==413
    assert client.post("/api/login",content=b" "*(BODY_LIMIT+1)).status_code==413


def test_smtp_envelope_without_network(monkeypatch):
    from account_tools import deliver
    from unittest.mock import MagicMock
    import ssl
    transport=MagicMock()
    monkeypatch.setattr("account_tools.smtplib.SMTP_SSL",transport)
    monkeypatch.setenv("SMTP_HOST","smtp.example.test")
    monkeypatch.setenv("SMTP_FROM","sender@example.test")
    monkeypatch.setenv("SMTP_PORT","465")
    monkeypatch.delenv("SMTP_USER",raising=False)
    monkeypatch.delenv("SMTP_PASSWORD",raising=False)
    deliver("reader@example.test")
    assert transport.call_args.args==("smtp.example.test",465)
    assert transport.call_args.kwargs["context"].verify_mode==ssl.CERT_REQUIRED
    client=transport.return_value.__enter__.return_value
    message=client.send_message.call_args.args[0]
    assert message["To"]=="reader@example.test"
    assert message.get_content().strip()=="Sign in to LostLink and open Notifications for updates."


def test_smtp_configuration(monkeypatch):
    from account_tools import deliver
    from unittest.mock import MagicMock
    transport=MagicMock()
    monkeypatch.setattr("account_tools.smtplib.SMTP_SSL",transport)
    for key in ("HOST","FROM","PORT","USER","PASSWORD"):
        monkeypatch.delenv("SMTP_"+key,raising=False)
    with pytest.raises(ValueError):
        deliver("example@example.test")
    monkeypatch.setenv("SMTP_HOST","mail.example.test")
    monkeypatch.setenv("SMTP_FROM","sender@example.test")
    monkeypatch.setenv("SMTP_USER","tester")
    with pytest.raises(ValueError):
        deliver("example@example.test")
    secret=secrets.token_hex(24)
    monkeypatch.setenv("SMTP_PASSWORD",secret)
    monkeypatch.setenv("SMTP_PORT","65536")
    with pytest.raises(ValueError):
        deliver("example@example.test")
    transport.assert_not_called()
    monkeypatch.delenv("SMTP_PORT")
    deliver("example@example.test")
    client=transport.return_value.__enter__.return_value
    client.login.assert_called_once_with("tester",secret)
    assert secret not in str(client.send_message.call_args.args[0])


def test_database_outage_and_next_request(isolated):
    from sqlalchemy.exc import OperationalError

    def unavailable():
        raise OperationalError("SELECT 1", {}, Exception("sensitive connection detail"))
    original = app.dependency_overrides[database]
    client = TestClient(app)
    app.dependency_overrides[database] = unavailable
    try:
        response = client.get("/api/health")
        assert response.status_code == 503
        assert "sensitive" not in response.text
    finally:
        app.dependency_overrides[database] = original
    assert client.get("/api/health").json()["database"] == "online"


def test_report_write_budget(isolated, monkeypatch):
    from limits import throttle
    import reports

    client = account("budget")
    uid = client.get("/api/me").json()["id"]
    for _ in range(20):
        throttle.check(("report-write", uid), 20)
    monkeypatch.setattr(reports, "encode", lambda row: pytest.fail("over-budget inference"))
    data = dict(kind="lost", title="Case", category="Other", day=str(date.today()),
                location="Library", description="Blue fabric case")
    result = client.post("/api/reports", data={"details":json.dumps(data)})
    assert result.status_code == 429 and result.headers["Retry-After"] == "60"
    assert client.get("/api/reports").json() == []


def test_password_change_budget_and_origin(isolated):
    client = account("rotation")
    preflight = client.options("/api/me/password", headers={
        "Origin":"https://external.invalid", "Access-Control-Request-Method":"POST"})
    assert "access-control-allow-origin" not in preflight.headers
    data = {"current":secrets.token_urlsafe(16), "password":secrets.token_urlsafe(16)}
    for _ in range(5):
        assert client.post("/api/me/password", json=data).status_code == 403
    assert client.post("/api/me/password", json=data).status_code == 429
    assert client.get("/api/me").status_code == 200
