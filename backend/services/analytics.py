from sqlalchemy import select,func
from ..models import Profile,Template,History
from ..schemas import Dashboard,Page,Record
from ..config import THRESHOLD


def history(db,profile_id,accepted,limit,offset):
    query = select(History)
    if profile_id is not None:
        query = query.where(History.profile_id==str(profile_id))
    if accepted is not None:
        query = query.where(History.accepted==accepted)
    count = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(History.timestamp.desc(),History.verification_id).limit(limit).offset(offset))
    items = []
    for row in rows:
        record = Record.model_validate(row)
        if record.policy is None and record.policy_version is None and record.threshold == THRESHOLD:
            record.policy, record.policy_version = "balanced", "legacy"
        items.append(record)
    return Page(items=items,total=count,limit=limit,offset=offset)


def dashboard(db):
    def count(table):
        return db.scalar(select(func.count()).select_from(table))
    total = count(History)
    yes = db.scalar(select(func.count()).select_from(History).where(History.accepted.is_(True)))
    return Dashboard(profiles=count(Profile),enrolled=count(Template),attempts=total,
                     accepted=yes,rejected=total-yes,average_ms=db.scalar(select(func.avg(History.duration_ms))),
                     recent=history(db,None,None,5,0).items)
