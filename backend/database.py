import json
from time import time
from sqlalchemy import create_engine, event, delete
from sqlalchemy.orm import Session
from fastapi import Request
from .models import Base, Challenge, Progress


def initialize(local):
    local.mkdir(parents=True, exist_ok=True, mode=0o700)
    engine = create_engine(f"sqlite:///{local / 'demo.sqlite3'}", hide_parameters=True,
                           connect_args={"check_same_thread":False,"timeout":5},
                           json_serializer=lambda x: json.dumps(x,allow_nan=False))
    @event.listens_for(engine, "connect")
    def pragmas(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA secure_delete=ON")
    Base.metadata.create_all(engine)
    # Add metadata only. Never rewrite legacy scores, thresholds or decisions.
    with engine.begin() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        for table in ("history", "challenges"):
            columns = {row[1] for row in conn.exec_driver_sql(f"PRAGMA table_info({table})")}
            for name, kind in (("policy","TEXT"), ("policy_version","TEXT"), ("threshold","REAL")):
                if name not in columns:
                    conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")
    purge(engine)
    return engine


def purge(engine):
    with engine.begin() as conn:
        conn.execute(delete(Challenge).where(Challenge.expires<=time()))
        conn.execute(delete(Progress).where(Progress.expires<=time()))


def database(request: Request):
    # Acquire before checking challenge state so concurrent submissions serialize.
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
