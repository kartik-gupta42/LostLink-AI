"""Local operator tools. Verify identity or digest consent outside LostLink first."""

import argparse
from email.message import EmailMessage
from getpass import getpass
import os
import smtplib
import ssl
from argon2 import PasswordHasher
from sqlalchemy import select, delete, func
from db import Session
from models import User, Notice
from access import LoginSession, MailCode
from organizations_schema import Audit, Member, Organization


def account(db, email):
    user = db.scalar(
        select(User).where(User.email == email.strip().lower()).with_for_update()
    )
    if not user:
        raise ValueError("Account unavailable")
    return user


def reset(db, email, password):
    if password != password.strip() or not 10 <= len(password) <= 128:
        raise ValueError("Use 10 to 128 characters without surrounding whitespace")
    user = account(db, email)
    db.execute(delete(MailCode).where(MailCode.email == user.email))
    user.password = PasswordHasher().hash(password)
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    db.add(
        Audit(
            org_id=user.home,
            actor=None,
            action="operator.password_reset",
            target=user.id,
        )
    )


def deliver(address, subject="New LostLink notifications", body="Sign in to LostLink and open Notifications for updates."):
    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip()
    user, password = os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD")
    if not host or not sender or bool(user) != bool(password):
        raise ValueError(
            "Set SMTP_HOST and SMTP_FROM. Supply SMTP_USER and SMTP_PASSWORD together."
        )
    raw = os.getenv("SMTP_PORT", "465")
    if not raw.isdecimal() or len(raw) > 5 or not 1 <= int(raw) <= 65535:
        raise ValueError("SMTP_PORT must be between 1 and 65535")
    message = EmailMessage()
    message["From"] = sender
    message["To"] = address
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP_SSL(
        host,
        int(raw),
        timeout=10,
        context=ssl.create_default_context(),
    ) as smtp:
        if user:
            smtp.login(user, password)
        smtp.send_message(message)


def digest(db, email, oid, send=deliver):
    user = account(db, email)
    membership = db.get(Member, (oid, user.id))
    if (
        not membership
        or not membership.accepted
        or db.get(Organization, oid).status != "active"
    ):
        raise ValueError("Active membership required")
    action = "notice.digest"
    previous = (
        db.scalar(
            select(func.max(Audit.target)).where(
                Audit.org_id == oid, Audit.actor == user.id, Audit.action == action
            )
        )
        or 0
    )
    latest = db.scalar(
        select(func.max(Notice.id)).where(
            Notice.org_id == oid,
            Notice.recipient == user.id,
            Notice.id > previous,
            Notice.seen.is_(False),
        )
    )
    if not latest:
        return False
    send(user.email)
    db.add(Audit(org_id=oid, actor=user.id, action=action, target=latest))
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--reset",
        action="store_true",
        help="Only after verifying the account holder in person",
    )
    group.add_argument(
        "--digest",
        type=int,
        metavar="ORG_ID",
        help="Only for a verified, opted-in recipient",
    )
    args = parser.parse_args()
    if args.reset:
        password = getpass("New password: ")
        if password != getpass("Repeat password: "):
            raise SystemExit("Passwords differ")
    with Session.begin() as db:
        if args.reset:
            reset(db, args.email, password)
            result = "Password changed and sessions revoked"
        else:
            result = (
                "Sent"
                if digest(db, args.email, args.digest)
                else "No new unread notices"
            )
    print(result)
