from typing import Annotated
from uuid import UUID
from fastapi import APIRouter,Depends,HTTPException,Query,Request,Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from . import schemas as s
from .models import Profile,Template,Consent
from .database import database
from secrets import compare_digest
from .security import authorized,login,digest
from .services import analytics,challenges,enrollment,verification

public = APIRouter(prefix="/api",tags=["System"])
api = APIRouter(prefix="/api",dependencies=[Depends(authorized)])
DB = Annotated[Session,Depends(database,scope="function")]


@public.get("/health")
def health(request: Request):
    return {"status":"ok","model":request.app.state.metrics["version"],"research_only":True}


@public.get("/model/metrics")
def metrics(request: Request):
    """Held-out aggregate report and separately labelled validation candidates."""
    return request.app.state.metrics


@public.post("/session",status_code=201)
async def session(request: Request,body:s.Login):
    """Exchange the local operator key for an expiring bearer token."""
    return login(request,body.key)


@api.delete("/session",tags=["System"],status_code=204)
async def logout(request: Request):
    request.app.state.sessions.pop(request.state.session,None)
    return Response(status_code=204)


@api.get("/policy", tags=["System"])
def policy(request: Request):
    return request.app.state.metrics["operating_points"][request.state.operator.policy]


@api.post("/policy", tags=["System"])
async def select_policy(request: Request, body: s.PolicyChange):
    """Require fresh operator proof even on an unlocked demonstration screen."""
    if not compare_digest(digest(body.key), request.app.state.operator):
        raise HTTPException(403,"Invalid operator key.")
    request.state.operator.policy = body.policy
    return policy(request)


def view(db,row):
    return s.User(profile_id=row.id,name=row.name,created=row.created,
                  last_verified=row.last_verified,enrolled=db.get(Template,row.id) is not None)


@api.post("/profiles",tags=["Profiles"],status_code=201)
def create(body:s.Create,db:DB) -> s.User:
    """Create a pseudonymous local profile only with explicit consent."""
    if not body.consent:
        raise HTTPException(403,"Consent to timing capture and local storage is required.")
    row = Profile(name=body.name)
    db.add(row)
    db.flush()
    db.add(Consent(profile_id=row.id))
    return view(db,row)


@api.get("/profiles",tags=["Profiles"])
def profiles(db:DB,limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0)) -> list[s.User]:
    return [view(db,row) for row in db.scalars(select(Profile).order_by(Profile.created.desc()).limit(limit).offset(offset))]


@api.get("/profiles/{id}",tags=["Profiles"])
def get_profile(id:UUID,db:DB) -> s.User:
    return view(db,challenges.profile(db,id))


@api.delete("/profiles/{id}",tags=["Profiles"],status_code=204)
def remove(id:UUID,db:DB):
    """Withdraw consent and cascade deletion of all local profile data."""
    db.delete(challenges.profile(db,id))
    return Response(status_code=204)


@api.post("/challenges",tags=["Challenges"],status_code=201)
def issue(body:s.Issue,request:Request,db:DB) -> s.Prompt:
    """Issue a new challenge, invalidating the previous one for this profile."""
    return challenges.issue(db,body,request.state.session,request.app.state.settings.challenge_seconds,policy(request))


@api.get("/challenges",tags=["Challenges"])
def current(profile_id:UUID,request:Request,db:DB) -> s.Prompt:
    return challenges.describe(challenges.current(db,profile_id,request.state.session))


@api.post("/enrollment/start",tags=["Enrollment"])
def start(body:s.Start,request:Request,db:DB) -> s.Status:
    return enrollment.start(db,body,request.app.state.settings.enrollment_seconds)


@api.get("/enrollment/{id}/status",tags=["Enrollment"])
def status(id:UUID,db:DB) -> s.Status:
    return enrollment.status(db,id)


@api.post("/enrollment/attempt",tags=["Enrollment"])
def attempt(body:s.Attempt,request:Request,db:DB) -> s.Status:
    """Submit one complete, uninterrupted enrollment attempt in relative milliseconds."""
    return enrollment.attempt(db,body,request.state.session)


@api.post("/enrollment/complete",tags=["Enrollment"])
def complete(body:s.Enrollment,db:DB) -> s.Status:
    return enrollment.finish(db,body)


@api.post("/enrollment/cancel",tags=["Enrollment"])
def cancel(body:s.Enrollment,db:DB) -> s.Status:
    return enrollment.finish(db,body,cancel=True)


@api.post("/verify",tags=["Verification"])
def verify(body:s.Attempt,request:Request,db:DB) -> s.Result:
    """Return an experimental behavioral match score and locked live policy decision."""
    return verification.submit(db,body,request.state.session,request.app.state.bundle)


@api.get("/history",tags=["Diagnostics"])
def history(db:DB,profile_id:UUID|None=None,accepted:bool|None=None,
            limit:int=Query(20,ge=1,le=100),offset:int=Query(0,ge=0)) -> s.Page:
    return analytics.history(db,profile_id,accepted,limit,offset)


@api.get("/dashboard",tags=["Diagnostics"])
def dashboard(db:DB) -> s.Dashboard:
    """Live decision counts without ground-truth accuracy claims."""
    return analytics.dashboard(db)
