from typing import Literal, Annotated
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints

Purpose = Literal["enroll","verify"]
Timing = Annotated[int,Field(strict=True,ge=0,le=180000)]
Trace = Annotated[list[Timing],Field(min_length=11,max_length=256)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    key: Annotated[str,Field(min_length=32,max_length=128)]


class PolicyChange(Login):
    policy: Literal["security","balanced"]


class Create(Input):
    name: Annotated[str,StringConstraints(strip_whitespace=True,min_length=1,max_length=48,pattern=r"^[\p{L}\p{N} ._-]+$")]
    consent: StrictBool


class Target(Input):
    profile_id: UUID


class Start(Target):
    confirm_replace: StrictBool = False
    restart: StrictBool = False


class Enrollment(Target):
    enrollment_id: UUID


class Issue(Target):
    purpose: Purpose


class Attempt(Target):
    challenge_id: UUID
    unit: Literal["ms"]
    press: Trace
    release: Trace
    interrupted: StrictBool
    text_matches: StrictBool


class User(BaseModel):
    profile_id: str
    name: str
    enrolled: bool
    created: float
    last_verified: float | None


class Status(BaseModel):
    profile_id: str
    enrollment_id: str | None
    count: int
    required: int = 5
    enrolled: bool
    expires: float | None


class Prompt(BaseModel):
    policy: str | None = None
    policy_version: str | None = None
    threshold: float | None = None
    challenge_id: str
    purpose: Purpose
    sentence: str
    expires: float


class Record(BaseModel):
    policy: str | None
    policy_version: str | None
    model_config = ConfigDict(from_attributes=True)
    verification_id: str
    profile_id: str
    timestamp: float
    score: float
    accepted: bool
    threshold: float
    model: str
    duration_ms: float


class Result(Record):
    message: str
    summary: dict[str,dict[str,float | None]]


class Page(BaseModel):
    items: list[Record]
    total: int
    offset: int
    limit: int


class Dashboard(BaseModel):
    profiles: int
    enrolled: int
    attempts: int
    accepted: int
    rejected: int
    average_ms: float | None
    recent: list[Record]
