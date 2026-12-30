from time import time
from uuid import uuid4
from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def identifier():
    return str(uuid4())


def owner():
    return ForeignKey("profiles.id", ondelete="CASCADE")


class Profile(Base):
    __tablename__ = "profiles"
    id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    name: Mapped[str]
    created: Mapped[float] = mapped_column(default=time)
    last_verified: Mapped[float | None]


class Consent(Base):
    __tablename__ = "consents"
    profile_id: Mapped[str] = mapped_column(owner(), primary_key=True)
    version: Mapped[str] = mapped_column(default="demo-v1")
    granted: Mapped[float] = mapped_column(default=time)


class Template(Base):
    __tablename__ = "templates"
    profile_id: Mapped[str] = mapped_column(owner(), primary_key=True)
    values: Mapped[list] = mapped_column(JSON)
    prompts: Mapped[list] = mapped_column(JSON)
    schema: Mapped[str]
    protocol: Mapped[str]
    model: Mapped[str]
    enrolled: Mapped[float]


class Progress(Base):
    __tablename__ = "progress"
    profile_id: Mapped[str] = mapped_column(owner(), primary_key=True)
    vectors: Mapped[list] = mapped_column(JSON, default=list)
    prompts: Mapped[list] = mapped_column(JSON, default=list)
    expires: Mapped[float]
    replacing: Mapped[bool]
    enrollment_id: Mapped[str] = mapped_column(default=identifier)


class Challenge(Base):
    __tablename__ = "challenges"
    profile_id: Mapped[str] = mapped_column(owner(), primary_key=True)
    id: Mapped[str] = mapped_column(default=identifier, unique=True)
    purpose: Mapped[str]
    prompt: Mapped[int]
    expires: Mapped[float]
    session: Mapped[str]
    policy: Mapped[str | None]
    policy_version: Mapped[str | None]
    threshold: Mapped[float | None]


class History(Base):
    __tablename__ = "history"
    verification_id: Mapped[str] = mapped_column(primary_key=True, default=identifier)
    profile_id: Mapped[str] = mapped_column(owner(), index=True)
    timestamp: Mapped[float] = mapped_column(default=time, index=True)
    accepted: Mapped[bool]
    score: Mapped[float]
    threshold: Mapped[float]
    model: Mapped[str]
    duration_ms: Mapped[float]
    policy: Mapped[str | None]
    policy_version: Mapped[str | None]
