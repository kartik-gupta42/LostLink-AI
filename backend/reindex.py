from sqlalchemy import select
from db import Session
from matching import encode
from schema_v1 import Report

if __name__ == "__main__":
    with Session.begin() as db:
        for report in db.scalars(select(Report).with_for_update()):
            report.features = encode(report)

