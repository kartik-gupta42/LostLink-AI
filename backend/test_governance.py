from test_tenants import onboard, submit, isolated
from test_workflow import password


def test_suspension(isolated):
    platform, a, b, member = onboard(isolated)
    uid = member.get("/api/me").json()["id"]
    path = f"/api/members/{uid}/suspended"
    assert a.get("/api/accounts").status_code == 403
    assert member.post(path).status_code == b.post(path).status_code == 403
    assert a.post(path).status_code == 200
    assert member.get("/api/workspace").status_code == 403
    assert member.get("/api/me").status_code == 200
    assert a.post(f"/api/members/{uid}/active").status_code == 200
    assert member.get("/api/workspace").status_code == 200
    assert platform.get("/api/accounts").status_code == 200
    assert platform.post(f"/api/accounts/{uid}/suspended").status_code == 200
    assert member.get("/api/me").status_code == 401
    login = dict(email="alex@campus.test", password=password)
    assert member.post("/api/login", json=login).status_code == 401
    assert platform.post(f"/api/accounts/{uid}/active").status_code == 200
    assert member.get("/api/me").status_code == 401
    assert member.post("/api/login", json=login).status_code == 200


def test_flags_and_summary(isolated):
    platform, a, b, member = onboard(isolated)
    rid = submit(a, "found").json()["id"]
    private = submit(a, "lost", "private").json()["id"]
    path = f"/api/complaints/{rid}?reason=spam"
    assert member.post(f"/api/complaints/{private}?reason=spam").status_code == 404
    assert b.post(path).status_code == 404
    assert member.post(path).status_code == member.post(path).status_code == 200
    assert member.get("/api/complaints").status_code == 403
    row, = a.get("/api/complaints").json()
    action = f"/api/complaints/{rid}/{row['author']}/reviewed"
    assert b.post(action).status_code == 404
    assert a.post(action).status_code == 200
    assert a.get("/api/complaints").json() == []
    assert member.get("/api/insights").status_code == 403
    assert a.get("/api/platform/insights").status_code == 403
    assert platform.get("/api/platform/insights").json()["lost"] == 1
    assert b.get("/api/insights").json()["found"] == 0
    assert a.get("/api/insights").json()["found"] == 1
    assert a.get("/api/insights?end=1999-01-01").json()["groups"] == []
    assert a.get("/api/reports?visibility=private&sort=title").json()[0]["id"] == private
    assert member.get("/api/reports?visibility=private").json() == []
    assert a.get("/api/reports?sort=unsupported").status_code == 422


def test_competing_reviews(isolated):
    import os
    import pytest
    from concurrent.futures import ThreadPoolExecutor
    from test_workflow import account, report

    if not os.getenv("TEST_DATABASE_URL"):
        pytest.skip("Requires PostgreSQL row locks")
    rid = report(account("finder"), "found")
    users = [account("first"), account("second")]
    admins = [account("deskA", isolated), account("deskB", isolated)]
    def claim(user):
        return user.post("/api/claims", json=dict(found=rid, evidence="Hidden silver key")).json()["id"]
    def decide(pair):
        admin, cid = pair
        return admin.post(f"/api/claims/{cid}/decision",
                          json=dict(action="approve", note="Checked at desk")).status_code
    with ThreadPoolExecutor(2) as pool:
        ids = list(pool.map(claim, users))
        assert sorted(pool.map(decide, zip(admins, ids))) == [200, 409]
    assert sorted(c["status"] for c in admins[0].get("/api/claims").json()) == ["approved","rejected"]
