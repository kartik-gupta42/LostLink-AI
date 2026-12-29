import json
from datetime import date

from test_workflow import account, isolated, report
from models import User


def onboard(db):
    platform, a, b, member = [
        account(name) for name in ("platform", "airport", "mall", "alex")
    ]
    with db.begin() as conn:
        conn.get(User, platform.get("/api/me").json()["id"]).platform = True
    for client, name, kind in [(a, "North", "Airport"), (b, "South", "Shopping mall")]:
        response = client.post(
            "/api/organizations",
            json=dict(
                name=name,
                kind=kind,
                email="office@example.test",
                country="India",
                city="Test City",
            ),
        )
        assert response.status_code == 201, response.text
        oid = response.json()["id"]
        client.headers["X-Organization"] = str(oid)
        assert client.get("/api/reports").status_code == 403
        assert platform.post(f"/api/platform/{oid}/active").status_code == 200
        assert client.get("/api/workspace").json()["role"] == "owner"
    first = int(a.headers["X-Organization"])
    assert (
        a.post(
            "/api/members", json=dict(email="alex@campus.test", role="member")
        ).status_code
        == 200
    )
    member.headers["X-Organization"] = str(first)
    assert member.get("/api/reports").status_code == 403
    assert member.post(f"/api/organizations/{first}/accept").status_code == 200
    return platform, a, b, member


def submit(client, kind, visibility="organization", **kw):
    fields = dict(
        title="Blue backpack",
        category="Bags",
        location="Main hall",
        day=str(date.today()),
        description="Two shoulder straps",
        secret="Hidden zipper",
        kind=kind,
        visibility=visibility,
    )
    return client.post("/api/reports", data={"details": json.dumps({**fields, **kw})})


def test_boundaries(isolated):
    platform, a, b, member = onboard(isolated)
    assert a.get("/api/platform").status_code == 403
    assert platform.get("/api/analytics").status_code == 403
    assert member.get("/api/members").status_code == 403
    assert member.get("/api/audit").status_code == 403
    for client in [a, b]:
        parent = client.post(
            "/api/places", json=dict(kind="Branch", name="West")
        ).json()["id"]
        child = client.post(
            "/api/places", json=dict(kind="Floor", name="Upper", parent=parent)
        ).json()["id"]
    assert (
        a.post(
            "/api/places", json=dict(kind="Room", name="Desk", parent=child)
        ).status_code
        == 404
    )
    assert submit(member, "lost", place_id=child).status_code == 404
    lost = report(member, "lost")
    found = report(a, "found")
    outsider = report(b, "found")
    assert [r["id"] for r in b.get("/api/reports").json()] == [outsider]
    assert [r["id"] for r in member.get(f"/api/reports/{lost}/matches").json()] == [
        found
    ]
    for suffix in ("photo", "edit", "matches"):
        assert b.get(f"/api/reports/{found}/{suffix}").status_code == 404
    assert b.post(f"/api/reports/{found}/withdraw").status_code == 404
    proof = dict(lost=lost, found=found, evidence="Hidden zipper inside")
    assert b.post("/api/claims", json=proof).status_code == 404
    cid = member.post("/api/claims", json=proof).json()["id"]
    assert b.get("/api/claims").json() == []
    assert (
        b.post(
            f"/api/claims/{cid}/decision",
            json=dict(action="approve", note="Proof seen"),
        ).status_code
        == 404
    )
    assert b.get("/api/notices").json() == []
    assert b.get("/api/analytics").json()["kinds"] == {"found": 1}
    assert platform.get("/api/platform").json()["reports"] == 3
    pid = a.post("/api/passports", json={"label": "Private keys"}).json()["id"]
    assert b.get(f"/api/passports/{pid}/qr").status_code == 404
    assert b.delete(f"/api/passports/{pid}").status_code == 404
    assert b.get("/api/passports").json() == []
    assert (
        b.get(
            "/api/reports", headers={"X-Organization": a.headers["X-Organization"]}
        ).status_code
        == 403
    )
    oid = a.headers["X-Organization"]
    assert platform.post(f"/api/platform/{oid}/suspended").status_code == 200
    assert a.get("/api/claims").status_code == 403
    assert member.get("/api/reports").status_code == 403


def test_consent_and_redaction(isolated):
    platform, a, b, member = onboard(isolated)
    assert submit(member, "lost", "public").status_code == 403
    for owner in [a, b]:
        assert (
            owner.put(
                "/api/organization/policy",
                json=dict(public=True, share=owner == a, window=7),
            ).status_code
            == 200
        )
    assert (
        submit(member, "lost", "public", brand="person@example.test").status_code == 422
    )
    assert (
        submit(member, "found", "public", colour="+91 12345 67890").status_code == 422
    )
    lost = submit(member, "lost", "public").json()["id"]
    found = submit(b, "found", "public", brand="Oak", colour="Blue").json()["id"]
    private = submit(a, "found", "private").json()["id"]
    path = f"/api/reports/{lost}/matches"
    assert member.get(path).json() == []
    assert member.get(f"/api/reports/{private}/photo").status_code == 404
    assert (
        b.put(
            "/api/organization/policy", json=dict(public=True, share=True, window=7)
        ).status_code
        == 200
    )
    rows = member.get(path).json()
    assert len(rows) == 1 and rows[0]["id"] == found
    assert (
        "location" not in rows[0]
        and "secret" not in rows[0]
        and "description" not in rows[0]
    )
    assert rows[0]["reasons"]["location"] == 0
    assert (
        member.post(
            "/api/claims", json=dict(found=found, evidence="Hidden zipper inside")
        ).status_code
        == 404
    )
    public = platform.get(
        "/api/public?colour=blue&brand=oak&country=india&limit=1"
    ).json()
    assert len(public) == 1 and public[0]["id"] == found and "author" not in public[0]
    assert (
        platform.put(
            "/api/platform", json=dict(registration=True, public_search=False)
        ).status_code
        == 200
    )
    assert platform.get("/api/public").json() == [] and member.get(path).json() == []


def test_custody_and_evidence(isolated):
    import cv2
    import numpy as np

    platform, a, b, owner = onboard(isolated)
    finder = account("finder")
    oid = a.headers["X-Organization"]
    assert (
        a.post(
            "/api/members", json=dict(email="finder@campus.test", role="staff")
        ).status_code
        == 200
    )
    assert finder.post(f"/api/organizations/{oid}/accept").status_code == 200
    finder.headers["X-Organization"] = oid
    found = report(finder, "found")
    base = f"/api/operations/{found}"
    data = {"status": "accepted", "note": "Secure locker"}
    assert owner.post(base + "/custody", json=data).status_code == 403
    assert b.post(base + "/custody", json=data).status_code == 404
    assert finder.post(base + "/custody", json=data).status_code == 200
    assert (
        finder.post(base + "/custody", json={**data, "status": "stored"}).status_code
        == 200
    )
    assert finder.post(f"/api/reports/{found}/withdraw").status_code == 409
    img = cv2.imdecode(np.frombuffer(a.get(base + "/qr").content, np.uint8), 0)
    link = cv2.QRCodeDetector().detectAndDecode(img)[0]
    assert f"/custody/{oid}/" in link
    path = "/api/custody/" + link.split("/")[-1]
    assert b.get(path).status_code == 404 and owner.get(path).status_code == 403
    assert a.get(path).json()["status"] == "stored"
    cid = owner.post(
        "/api/claims", json=dict(found=found, evidence="Pocket with a ring")
    ).json()["id"]
    claim = f"/api/claims/{cid}"
    assert b.post(claim + "/evidence", json=data).status_code in [404, 422]
    assert (
        a.post(claim + "/evidence", json=dict(note="Which metal?")).status_code == 200
    )
    decision = dict(action="approve", note="Proof accepted")
    assert a.post(claim + "/decision", json=decision).status_code == 409
    assert (
        owner.post(claim + "/evidence", json=dict(note="Gold ring")).status_code == 200
    )
    assert a.post(claim + "/decision", json=decision).status_code == 200
    assert (
        a.post(
            claim + "/decision", json=dict(action="handover", note="Owner collected")
        ).status_code
        == 200
    )
    assert a.get(path).json()["status"] == "handed over"
    assert len(a.get(path).json()["events"]) == 3
    assert a.get("/api/analytics").json()["recovery_rate"] == 100
    assert not any(
        e["action"].startswith("custody") for e in b.get("/api/audit").json()
    )


def test_duplicate_moderation(isolated):
    _, a, b, m = onboard(isolated)
    x, y, z = [report(m, "lost") for i in range(3)]
    base = f"/api/operations/{x}"
    assert a.get(base + "/similar").json()[0]["score"] == 100
    assert b.get(base + "/similar").status_code == 404
    assert a.post(base + f"/duplicates/{y}?action=merge").status_code == 200
    assert a.post(base + f"/duplicates/{z}?action=dismiss").status_code == 200
    assert a.get(base + "/similar").json() == []
    assert a.post(base + "/moderate?action=hide").status_code == 200
    assert a.post(base + "/moderate?action=restore").status_code == 200
    assert "merged" in [r["status"] for r in m.get("/api/reports").json()]


def test_throttle():
    from limits import Throttle
    import pytest
    from fastapi import HTTPException

    limiter = Throttle()
    limiter.check("one", 1)
    with pytest.raises(HTTPException) as exc:
        limiter.check("one", 1)
    assert exc.value.status_code == 429
    limiter.check("two", 1)


def test_concurrent_approvals(isolated):
    import os
    import pytest
    from concurrent.futures import ThreadPoolExecutor

    if not os.getenv("TEST_DATABASE_URL"):
        pytest.skip("Requires PostgreSQL row locks")
    finder, first, second = account("one"), account("two"), account("three")
    reviewers = [account("reviewer1", isolated), account("reviewer2", isolated)]
    found = report(finder, "found")
    ids = [
        client.post(
            "/api/claims", json=dict(found=found, evidence="Evidence in person")
        ).json()["id"]
        for client in (first, second)
    ]

    def approve(i):
        return (
            reviewers[i]
            .post(
                f"/api/claims/{ids[i]}/decision",
                json=dict(action="approve", note="Proof confirmed"),
            )
            .status_code
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(approve, [0, 1])) == [200, 409]
    assert sorted(c["status"] for c in reviewers[0].get("/api/claims").json()) == [
        "approved",
        "rejected",
    ]


def test_pages_and_events(isolated, monkeypatch):
    import events, pytest
    from fastapi import HTTPException

    monkeypatch.setattr(events, "Session", isolated)
    platform, a, b, member = onboard(isolated)
    org = int(a.headers["X-Organization"])
    session = member.cookies["session"]
    assert events.revision(session, org) == 0
    with pytest.raises(HTTPException) as denied:
        events.revision(session, int(b.headers["X-Organization"]))
    assert denied.value.status_code == 403
    lost = submit(member, "lost").json()["id"]
    submit(a, "found")
    submit(a, "found", "private")
    assert member.get("/api/totals").json() == dict(lost=1, found=1, mine=1)
    assert len(member.get("/api/reports?mine=true").json()) == 1
    assert member.get("/api/reports?limit=1&offset=1").json()[0]["id"] == lost
    assert events.revision(session, org) > 0
    member.post("/api/logout")
    with pytest.raises(HTTPException) as revoked:
        events.revision(session, org)
    assert revoked.value.status_code == 401


def test_operator_workflows(isolated):
    import secrets
    import pytest
    from account_tools import reset, digest
    from models import Notice

    platform, a, b, member = onboard(isolated)
    org = int(a.headers["X-Organization"])
    email = "alex@campus.test"
    uid = member.get("/api/me").json()["id"]
    sent = []
    with isolated.begin() as db:
        db.add(Notice(org_id=org, recipient=uid, message="Private report"))
    with isolated.begin() as db:
        assert digest(db, email, org, sent.append)
    with isolated.begin() as db:
        assert not digest(db, email, org, sent.append)
        with pytest.raises(ValueError):
            digest(db, email, int(b.headers["X-Organization"]), sent.append)
    assert sent == [email]
    password = secrets.token_urlsafe(20)
    with isolated.begin() as db:
        reset(db, email, password)
    assert member.get("/api/me").status_code == 401
    assert (
        member.post("/api/login", json=dict(email=email, password=password)).status_code
        == 200
    )
    for n in range(11):
        response = member.post(
            "/api/login", json=dict(email="unknown@example.test", password=password)
        )
    assert response.status_code == 429
    stats = platform.get("/api/platform").json()
    assert (
        stats["throttled"] >= 1 and stats["handovers"] == [] and stats["reporters"] == 0
    )


def test_alert_suppression_preserves_browsable_matches(isolated):
    best, other, owner = [account(n) for n in ("best", "other", "owner")]
    first = submit(best, "found").json()["id"]
    second = submit(other, "found", title="Large blue backpack").json()["id"]
    lost = submit(owner, "lost").json()["id"]
    rows = owner.get(f"/api/reports/{lost}/matches").json()
    assert [r["id"] for r in rows] == [first, second]
    assert 55 <= rows[1]["score"] < rows[0]["score"]
    assert len(owner.get("/api/notices").json()) == 1
    assert len(best.get("/api/notices").json()) == 1
    assert other.get("/api/notices").json() == []


def test_reassigned_staff_claim_scope(isolated):
    _, admin, other, staff = onboard(isolated)
    west, east = [admin.post("/api/places", json={"kind": "Branch", "name": n}).json()["id"]
                  for n in ("West", "East")]
    lost = submit(staff, "lost", place_id=west).json()["id"]
    found = submit(admin, "found", place_id=west).json()["id"]
    nearby = submit(admin, "found", place_id=east).json()["id"]
    proof = dict(found=found, lost=lost, evidence="Distinct zipper pull")
    cid = staff.post("/api/claims", json=proof).json()["id"]
    assert admin.post("/api/members", json=dict(
        email="alex@campus.test", role="staff", place_id=east)).status_code == 200
    assert staff.get("/api/claims").json() == []
    assert staff.get(f"/api/reports/{lost}/edit").status_code == 404
    assert staff.post("/api/claims", json={**proof, "found": nearby}).status_code == 403
    assert staff.post(f"/api/claims/{cid}/evidence", json={"note":"Another detail"}).status_code == 404
    assert staff.post(f"/api/operations/{found}/custody",
                      json=dict(status="accepted",note="West desk")).status_code == 404
    assert other.get("/api/claims").json() == []
    assert admin.get("/api/claims").json()[0]["status"] == "pending"


def test_alert_grouping_and_repeat_submission(isolated):
    first, second, owner = [account(name) for name in ("first", "second", "owner")]
    for client in (first, second):
        assert submit(client, "found").status_code == 201
    lost = submit(owner, "lost").json()["id"]
    assert submit(owner, "lost").status_code == 201
    for client in (owner, first, second):
        assert len(client.get("/api/notices").json()) == 1
    for _ in range(2):
        pairs = owner.get(f"/api/reports/{lost}/matches").json()
        assert len(pairs) == 2
        assert all(row["decision"] == "strong" for row in pairs)
    assert len(owner.get("/api/notices").json()) == 1
    assert len(owner.get("/api/reports?mine=true").json()) == 2


def test_manual_review_is_scoped_and_never_approves(isolated):
    platform, admin, other, owner = onboard(isolated)
    finder = account("reviewfinder")
    oid = admin.headers["X-Organization"]
    assert admin.post(
        "/api/members", json=dict(email="reviewfinder@campus.test", role="member")
    ).is_success
    assert finder.post(f"/api/organizations/{oid}/accept").is_success
    finder.headers["X-Organization"] = oid
    found = submit(finder, "found", brand="Oak").json()["id"]
    lost = submit(owner, "lost", brand="Elm").json()["id"]
    matches = owner.get(f"/api/reports/{lost}/matches").json()
    assert matches[0]["id"] == found and matches[0]["decision"] == "uncertain"
    assert matches[0]["manual_review_only"]
    path = f"/api/operations/{lost}/similar?duplicates=false"
    assert owner.get(path).status_code == 403
    assert other.get(path).status_code == 404
    reviewed = admin.get(path).json()[0]
    assert reviewed["decision"] == "uncertain"
    assert "Hidden zipper" not in str(reviewed)
    assert "checks" not in reviewed
    messages = admin.get("/api/notices").json()
    assert sum("Manual review" in n["message"] for n in messages) == 1
    assert "Hidden zipper" not in str(messages)
    assert not owner.get("/api/notices").json()
    assert not other.get("/api/notices").json()
    assert admin.get("/api/claims").json() == []
    private = submit(owner, "lost", "private").json()["id"]
    assert admin.get("/api/notices").json() == messages
    assert (
        admin.get(f"/api/operations/{private}/similar?duplicates=false").status_code
        == 404
    )
