from time import time,perf_counter
from fastapi import HTTPException
from ..config import VERSION,SCHEMA,PROTOCOL
from ..models import History,Template
from ..schemas import Result,Record
from ..policy import decide
from . import challenges as ch,machine


def submit(db,body,session,bundle):
    begin = perf_counter()
    user = ch.profile(db,body.profile_id)
    template = db.get(Template,user.id)
    if not template:
        raise HTTPException(409,"Complete enrollment first.")
    if (template.schema,template.protocol,template.model)!=(SCHEMA,PROTOCOL,VERSION):
        raise HTTPException(409,"Incompatible profile. Re-enroll with confirmation.")
    locked = ch.current(db,user.id,session)
    if locked.purpose == "verify" and (not locked.policy or not locked.policy_version or locked.threshold is None):
        raise HTTPException(410,"Missing policy. Request a fresh challenge.")
    vector,_ = ch.consume(db,body,session,"verify")
    score,_,summary = machine.match(bundle,vector,template.values)
    accepted = decide(score, locked.threshold)
    user.last_verified = time()
    record = History(profile_id=user.id,timestamp=user.last_verified,accepted=accepted,
                     score=score,threshold=locked.threshold,policy=locked.policy,
                     policy_version=locked.policy_version,model=VERSION,
                     duration_ms=(perf_counter()-begin)*1000)
    db.add(record)
    db.flush()
    return Result(**Record.model_validate(record).model_dump(),summary=summary,
                  message="Behavioral match accepted." if accepted else "Behavioral match rejected.")
