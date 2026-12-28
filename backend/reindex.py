from sqlalchemy import select
from db import Session
from matching import encode
from models import Report


def reindex(db):
    """Caller owns the transaction. Only derived features are assigned."""
    count = 0
    for report in db.scalars(select(Report).order_by(Report.id).with_for_update()):
        report.features = encode(report)
        count += 1
    return count


if __name__ == "__main__":
    with Session.begin() as db:
        count = reindex(db)
    print(f"Reindexed {count} reports")
