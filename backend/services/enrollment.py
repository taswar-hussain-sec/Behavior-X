from time import time
from fastapi import HTTPException
from ..models import Progress,Template,Consent
from ..schemas import Status
from ..config import SCHEMA,PROTOCOL,VERSION
from . import challenges as ch, machine


def status(db,key):
    key = ch.profile(db,key).id
    state = db.get(Progress,key)
    enrolled = db.get(Template,key) is not None
    if state and state.expires<=time():
        db.delete(state)
        state = None
    return Status(profile_id=key,enrolled=enrolled,
                  enrollment_id=state.enrollment_id if state else None,
                  count=len(state.vectors) if state else (5 if enrolled else 0),
                  expires=state.expires if state else None)


def start(db,body,ttl):
    key = ch.profile(db,body.profile_id).id
    if not db.get(Consent,key):
        raise HTTPException(403,"Timing consent required.")
    replacing = db.get(Template,key) is not None
    if replacing and not body.confirm_replace:
        raise HTTPException(409,"Confirm replacement of the existing enrollment.")
    old = db.get(Progress,key)
    if old:
        if old.expires>time() and not body.restart:
            raise HTTPException(409,"Enrollment active. Confirm restart to discard progress.")
        db.delete(old)
        db.flush()
    ch.clear(db,key)
    db.add(Progress(profile_id=key,replacing=replacing,expires=time()+ttl))
    db.flush()
    return status(db,key)


def attempt(db,body,session):
    key = ch.profile(db,body.profile_id).id
    state = ch.active(db,key)
    vector,prompt = ch.consume(db,body,session,"enroll")
    if len(state.vectors)>=5 or prompt in state.prompts:
        raise HTTPException(409,"Attempt already counted.")
    state.vectors = state.vectors+[machine.nullable(vector)]
    state.prompts = state.prompts+[prompt]
    return status(db,key)


def finish(db,body,cancel=False):
    key = ch.profile(db,body.profile_id).id
    state = ch.active(db,key)
    if state.enrollment_id!=str(body.enrollment_id):
        raise HTTPException(409,"Stale enrollment session.")
    if not cancel:
        if len(state.vectors)!=5 or len(set(state.prompts))!=5:
            raise HTTPException(409,"Five distinct attempts are required.")
        if db.get(Template,key) and not state.replacing:
            raise HTTPException(409,"Replacement was not confirmed.")
        db.merge(Template(profile_id=key,values=machine.enroll(state.vectors),prompts=state.prompts,
                          schema=SCHEMA,protocol=PROTOCOL,model=VERSION,enrolled=time()))
    db.delete(state)
    ch.clear(db,key)
    db.flush()
    return status(db,key)
