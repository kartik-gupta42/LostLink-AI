import sys
from sqlalchemy import select
from db import Session
from schema_v1 import User

if __name__ == "__main__":
    with Session.begin() as db:
        account = db.scalar(select(User).where(User.email == sys.argv[1].lower()))
        if not account:
            raise SystemExit("Register this account first")
        account.admin = True
        print("Granted administrator access to", account.email)

