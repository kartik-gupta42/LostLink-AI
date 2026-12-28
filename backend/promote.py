import argparse
from sqlalchemy import select
from db import Session
from models import User
from organizations_schema import Member

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("email")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--platform", action="store_true")
    options.add_argument("--org", type=int)
    args = parser.parse_args()
    with Session.begin() as db:
        account = db.scalar(select(User).where(User.email == args.email.lower()))
        if not account:
            raise SystemExit("Register this account first")
        if args.platform:
            account.platform = True
        else:
            member = db.get(Member, (args.org or account.home, account.id))
            if not member or not member.accepted:
                raise SystemExit("Accepted membership required")
            if member.role != "owner":
                member.role = "admin"
        print(
            "Granted",
            "platform" if args.platform else "organization",
            "administrator access",
        )
