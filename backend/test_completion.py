import secrets
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from test_workflow import isolated, app, account, password
from access import MailCode
from limits import throttle
import mailbox_codes as mail


def test_mail_lifecycle(isolated,monkeypatch):
    codes=[]
    monkeypatch.setenv("REQUIRE_EMAIL_VERIFICATION","true")
    monkeypatch.setenv("SMTP_HOST","smtp.invalid")
    monkeypatch.setenv("SMTP_FROM","test@example.test")
    monkeypatch.setattr(mail,"deliver",lambda email,subject,body:codes.append(body.split(" is ")[1][:8]))
    client=TestClient(app,headers={"X-LostLink":"1"})
    user=dict(email="mail@example.test",password=password,name="Demo")
    def request(purpose):
        return client.post("/api/auth/code",json=dict(email=user["email"],purpose=purpose))
    assert client.post("/api/register",json=user).status_code==400
    response=request("registration")
    assert response.status_code==200 and codes[-1] not in response.text
    assert request("registration").status_code==429
    with isolated() as db:
        assert db.query(MailCode).one().digest!=codes[-1]
    assert client.post("/api/register",json=dict(**user,code=codes[-1])).json()["verified"]
    assert client.post("/api/register",json=dict(**user,code=codes[-1])).status_code==400
    throttle.groups.clear()
    assert request("password reset").is_success
    new=secrets.token_urlsafe(16)
    change=dict(current=password,password=new,code=codes[-1])
    assert client.post("/api/me/password",json=change).status_code==400
    reset=dict(email=user["email"],password=new,code=codes[-1])
    assert client.post("/api/auth/reset",json=reset).is_success
    assert client.get("/api/me").status_code==401
    assert client.post("/api/auth/reset",json=reset).status_code==400
    assert client.post("/api/login",json=dict(email=user["email"],password=new)).is_success
    throttle.groups.clear()
    assert client.post("/api/me/code?purpose=password%20change").is_success
    assert client.post("/api/me/password",json=dict(current=new,password=password,code=codes[-1])).is_success


def test_mail_failures(isolated,monkeypatch):
    client=account("mailbox")
    monkeypatch.delenv("SMTP_HOST",raising=False)
    path="/api/me/code?purpose=verification"
    assert client.post(path).status_code==503
    monkeypatch.setenv("SMTP_HOST","smtp.invalid")
    monkeypatch.setenv("SMTP_FROM","test@example.test")
    def fail(*args):
        raise OSError("sensitive")
    monkeypatch.setattr(mail,"deliver",fail)
    assert client.post(path).status_code==503
    codes=[]
    monkeypatch.setattr(mail,"deliver",lambda a,b,c:codes.append(c.split(" is ")[1][:8]))
    throttle.groups.clear()
    assert client.post(path).is_success
    with isolated.begin() as db:
        db.query(MailCode).one().expires=datetime.now(timezone.utc)-timedelta(seconds=1)
    verify=lambda code:client.post("/api/me/verify",json={"code":code})
    assert verify(codes[-1]).status_code==400
    throttle.groups.clear()
    client.post(path)
    for i in range(5):
        assert verify(str((int(codes[-1])+1)%100000000).zfill(8)).status_code==400
    assert verify(codes[-1]).status_code==400
    with isolated.begin() as db:
        db.query(MailCode).one().expires=datetime.now(timezone.utc)-timedelta(seconds=1)
    throttle.groups.clear()
    client.post(path)
    assert verify(codes[-1]).json()["verified"]
