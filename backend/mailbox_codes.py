"""Mailbox challenges with purpose binding and no plaintext at rest."""
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError

from access import MailCode
from account_tools import deliver
from limits import throttle


def required():
    return os.getenv("REQUIRE_EMAIL_VERIFICATION", "false").lower() in {"1","true","yes"}


def configured():
    return all(os.getenv(k, "").strip() for k in ("SMTP_HOST", "SMTP_FROM"))


def digest(email, purpose, code):
    material = f"mail-v1\0{email}\0{purpose}\0{code}".encode()
    return hmac.digest(os.environ["JWT_SECRET"].encode(), material, "sha256").hex()


def utc(value):
    return value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)


def issue(db, email, purpose, client):
    if not configured():
        raise HTTPException(503, "Email is unavailable. Contact the local operator.")
    throttle.check(("mail-client", client), 15, 900)
    throttle.check(("mail-minute",email),1)
    throttle.check(("mail-window",email),4,900)
    now = datetime.now(timezone.utc)
    db.execute(delete(MailCode).where(MailCode.expires <= now))
    row = db.get(MailCode,(email,purpose),with_for_update=True)
    if row is None:
        row=MailCode(email=email,purpose=purpose)
        db.add(row)
    elif utc(row.expires) > now + timedelta(minutes=9):
        raise HTTPException(429, "Wait a minute before requesting a new code.")
    code=f"{secrets.randbelow(100000000):08d}"
    row.digest=digest(email,purpose,code)
    row.attempts=0
    row.expires=now+timedelta(minutes=10)
    try:
        db.flush()
        deliver(email,"LostLink account confirmation",
                f"Your code for {purpose} is {code}. It expires in ten minutes. Never share it. Ignore unsolicited requests.")
        db.commit()
    except (OSError, ValueError, IntegrityError):
        db.rollback()
        raise HTTPException(503,"Email could not be submitted. Try again later.") from None


def consume(db,email,purpose,code):
    row=db.get(MailCode,(email,purpose),with_for_update=True)
    if row and utc(row.expires)>datetime.now(timezone.utc) and row.attempts<5:
        if hmac.compare_digest(row.digest,digest(email,purpose,code or "")):
            db.delete(row)
            return
        row.attempts+=1
        db.commit()
    raise HTTPException(400,"Invalid or expired code. Request another if needed.")
