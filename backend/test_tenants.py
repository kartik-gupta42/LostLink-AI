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
