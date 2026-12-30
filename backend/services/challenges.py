import secrets
from time import time
from fastapi import HTTPException
from sqlalchemy import delete
from ..models import Challenge,Consent,Profile,Progress,Template
from ..prompts import SENTENCES
from ..schemas import Prompt
from ..validation import extract


def profile(db,key):
    user = db.get(Profile,str(key))
    if not user:
        raise HTTPException(404,"Profile not found.")
    return user


def active(db,key):
    state = db.get(Progress,str(key))
    if not state or state.expires<=time():
        raise HTTPException(410,"Enrollment unavailable or expired. Start again.")
    return state


def clear(db,key):
    db.execute(delete(Challenge).where(Challenge.profile_id==str(key)))


def describe(row):
    return Prompt(policy=row.policy,policy_version=row.policy_version,threshold=row.threshold,challenge_id=row.id,purpose=row.purpose,sentence=SENTENCES[row.prompt],expires=row.expires)


def issue(db,body,session,ttl,point):
    key = profile(db,body.profile_id).id
    if not db.get(Consent,key):
        raise HTTPException(403,"Timing consent required.")
    expires = time()+ttl
    if body.purpose=="enroll":
        state = active(db,key)
        if len(state.vectors)>=5:
            raise HTTPException(409,"Complete the five collected attempts.")
        used = state.prompts
        expires = min(expires,state.expires)
    else:
        template = db.get(Template,key)
        if not template:
            raise HTTPException(409,"Complete enrollment first.")
        used = template.prompts
    previous = db.get(Challenge,key)
    options = set(range(len(SENTENCES)))-set(used)
    if previous:
        options.discard(previous.prompt)
    clear(db,key)
    row = Challenge(profile_id=key,session=session,purpose=body.purpose,
                    prompt=secrets.choice(sorted(options)),expires=expires)
    if body.purpose == "verify":
        row.policy = point["policy"]
        row.policy_version = point["policy_version"]
        row.threshold = point["threshold"]
    db.add(row)
    db.flush()
    return describe(row)


def current(db,key,session):
    profile(db,key)
    row = db.get(Challenge,str(key))
    if not row or row.expires<=time() or row.session!=session:
        raise HTTPException(410,"No active challenge. Request a new one.")
    return row


def consume(db,body,session,purpose):
    key = str(body.profile_id)
    row = current(db,key,session)
    if row.id!=str(body.challenge_id) or row.purpose!=purpose:
        raise HTTPException(409,"Challenge replaced or wrong purpose. Request a new one.")
    if not db.get(Consent,key):
        raise HTTPException(403,"Timing consent required.")
    if body.interrupted or not body.text_matches:
        # Invalidate this challenge even though the HTTP response is an error.
        db.delete(row)
        db.commit()
        raise HTTPException(422,"Attempt interrupted or incorrect. Request a new challenge.")
    vector = extract(body)
    db.delete(row)
    return vector,row.prompt
