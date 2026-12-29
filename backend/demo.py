"""Operate only on a dedicated empty local demonstration database."""
import argparse
from datetime import date
from pathlib import Path
import json
import os
import re
import secrets

import ipaddress, sys
def local(event, args):
    if event in ("socket.connect","socket.getaddrinfo"):
        host=args[1][0] if event=="socket.connect" else args[0]
        if host in (None, "localhost"): return
        try:
            if ipaddress.ip_address(host).is_loopback: return
        except ValueError:
            pass
        raise PermissionError("Local testing only")
sys.addaudithook(local)

from dotenv import dotenv_values
from sqlalchemy import select, func
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1] / ".local" / "final"


def configure():
    name = (ROOT / "dbname").read_text().strip()
    url = make_url(dotenv_values(".env")["DATABASE_URL"])
    if not (re.fullmatch(r"ll_final_[a-zA-Z0-9_]+", name) and
            name != url.database and url.host in ("localhost", "127.0.0.1", "::1")
            and url.get_backend_name() == "postgresql" and not url.query):
        raise SystemExit("Use a separate ll_final_ database on local PostgreSQL")
    os.environ.update(DATABASE_URL=url.set(database=name).render_as_string(hide_password=False),
                      JWT_SECRET=secrets.token_urlsafe(40), WEB_URL="http://localhost:5177",
                      REQUIRE_EMAIL_VERIFICATION="false", SMTP_HOST="", SMTP_FROM="")


def seed():
    from db import Session
    from auth import hasher
    from models import User, Report
    from organizations_schema import Organization, Member, Place
    from reports import candidates, notify_matches
    from matching import encode
    credentials = {}
    with Session.begin() as db:
        if db.scalar(select(func.count()).select_from(User)) or db.scalar(select(func.count()).select_from(Report)):
            raise SystemExit("Expected an empty migrated demo database")
        org = Organization(name="Cedar Institute", kind="Educational institution",
                           status="active", profile=dict(country="India", city="Demo City", email="desk@example.test"))
        db.add(org)
        db.flush()
        branch = Place(org_id=org.id, name="North Library", kind="Branch")
        db.add_all([branch, Place(org_id=org.id, name="South Hall", kind="Branch")])
        db.flush()
        people = {}
        for key in ("student", "finder", "desk", "platform"):
            password = secrets.token_urlsafe(20)
            email = key + "@example.test"
            credentials[key] = dict(email=email, password=password)
            user = User(name="Demo " + key, email=email, home=org.id if key!="platform" else 2,
                        password=hasher.hash(password), platform=key=="platform")
            db.add(user)
            db.flush()
            people[key] = user.id
            db.add(Member(user_id=user.id, org_id=user.home, accepted=True,
                          role="owner" if key=="desk" else "member"))
        for i, (category, title, brand) in enumerate([
            ("Bags","Navy hiking backpack","Summit"),
            ("Bags","Navy hiking backpack","Summit"),
            ("Bags","Blue hiking rucksack","Ridge"),
            ("Keys","Two bicycle keys","Cycle")]):
            item = Report(org_id=org.id, place_id=branch.id, location=branch.name,
                          day=date.today(), kind="found" if i else "lost",
                          author=people["finder" if i else "student"], title=title, category=category,
                          brand=brand, colour="blue", secret="Silver star inside the lining" if i<2 else "",
                          description="Blue woven strap with two brass keys" if i==3 else
                          "Navy canvas day pack with two padded straps and a reflective stripe")
            item.features = encode(item)
            db.add(item)
            db.flush()
            notify_matches(db, item, candidates(db,item))
            if not i:
                lost = item
        print([(r.id, score["decision"], score["score"]) for r, score in candidates(db,lost)])
        with (ROOT / "credentials.json").open("x", encoding="utf8") as file:
            json.dump(credentials, file, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["seed", "serve", "migrate"])
    action = parser.parse_args().action
    configure()
    if action == "seed":
        seed()
    elif action == "migrate":
        from alembic.config import Config
        from alembic import command
        command.upgrade(Config("alembic.ini"), "head")
    else:
        import uvicorn
        uvicorn.run("main:app", host="127.0.0.1", port=8017, access_log=False)
