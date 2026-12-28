"""Exercise the real Alembic upgrade in an isolated PostgreSQL schema."""

import os
import secrets
import subprocess
import sys

import pytest
from sqlalchemy import create_engine, text


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="PostgreSQL required")
def test_upgrade_keeps_legacy_rows():
    url = os.environ["TEST_DATABASE_URL"]
    root = create_engine(url)
    schema = "migration_" + secrets.token_hex(8)
    with root.begin() as conn:
        conn.execute(text(f"CREATE SCHEMA {schema}"))
    env = dict(
        os.environ,
        DATABASE_URL=url,
        PGOPTIONS="-csearch_path=" + schema,
        LEGACY_ORG_NAME="Example campus",
    )

    def upgrade(version):
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", version], env=env, check=True
        )

    try:
        upgrade("002")
        with root.begin() as conn:
            conn.execute(text(f"SET LOCAL search_path={schema}"))
            conn.execute(
                text("""INSERT INTO users(id,name,email,password,admin) VALUES
              (12,'Owner','owner@example.test','disabled',false),(19,'Reviewer','review@example.test','disabled',true)""")
            )
            conn.execute(
                text("""INSERT INTO reports
              (id,author,kind,title,category,description,location,day,secret,features)
              VALUES (17,19,'found','Keys','Keys','Brass keys','Lobby',CURRENT_DATE,'private','{}')""")
            )
            conn.execute(
                text(
                    "INSERT INTO claims(id,claimant,found,evidence) VALUES (9,12,17,'hidden detail')"
                )
            )
            conn.execute(
                text("INSERT INTO notices(id,recipient,message) VALUES (2,12,'test')")
            )
            conn.execute(
                text("INSERT INTO passports(id,owner,label) VALUES (4,12,'keys')")
            )
        upgrade("head")
        with root.begin() as conn:
            conn.execute(text(f"SET LOCAL search_path={schema}"))
            assert (
                conn.scalar(text("SELECT name FROM organizations WHERE id=1"))
                == "Example campus"
            )
            assert (
                conn.scalar(
                    text("SELECT role FROM memberships WHERE org_id=1 AND user_id=19")
                )
                == "admin"
            )
            assert not conn.scalar(text("SELECT platform FROM users WHERE id=19"))
            assert conn.execute(
                text("SELECT id,claimant,found,org_id FROM claims")
            ).one() == (9, 12, 17, 1)
            for table in ("reports", "notices", "passports"):
                assert conn.scalar(text(f"SELECT org_id FROM {table}")) == 1
    finally:
        with root.begin() as conn:
            conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
        root.dispose()
