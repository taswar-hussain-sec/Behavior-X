"""Single local operator. No passwords or persistent session tokens."""
from collections import deque
from dataclasses import dataclass


from hashlib import sha256
from secrets import token_urlsafe,compare_digest
from time import monotonic,time
from fastapi import Depends,HTTPException,Request
from fastapi.security import HTTPBearer
from starlette.responses import JSONResponse
from .config import ORIGINS

@dataclass
class OperatorSession:
    expires: float
    policy: str = "security"


bearer = HTTPBearer(auto_error=False)


def digest(secret):
    return sha256(secret.encode()).hexdigest()


def operator_key(local):
    path = local/"operator.key"
    if not path.exists():
        with path.open("x") as f:
            path.chmod(0o600)
            f.write(token_urlsafe(32)+"\n")
    key = path.read_text().strip()
    if len(key)<32:
        raise RuntimeError("Invalid operator key")
    return digest(key)


def login(request,key):
    state = request.app.state
    if not compare_digest(digest(key),state.operator):
        raise HTTPException(401,"Invalid local key.")
    raw = token_urlsafe(32)
    expires = time()+state.settings.session_seconds
    state.sessions = {k:v for k,v in state.sessions.items() if v.expires>time()}
    if len(state.sessions)>=16:
        raise HTTPException(429,"Too many active sessions.")
    state.sessions[digest(raw)] = OperatorSession(expires)
    return dict(token=raw,expires=expires)


async def authorized(request: Request, credentials=Depends(bearer)):
    key = digest(credentials.credentials) if credentials else ""
    operator = request.app.state.sessions.get(key)
    if not operator or operator.expires<=time():
        raise HTTPException(401,"Open a local operator session.")
    request.state.operator = operator
    request.state.session = key
    return key


class Guard:
    """Bound actual streamed bytes, including requests without Content-Length."""
    def __init__(self,app,settings):
        self.app,self.cfg = app,settings
        self.calls,self.logins = deque(),deque()

    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        async def fail(code,detail):
            await JSONResponse({"detail":detail},status_code=code)(scope,receive,send)
        headers = dict(scope["headers"])
        origin = headers.get(b"origin",b"").decode("latin1")
        if origin and origin not in ORIGINS:
            return await fail(403,"Origin not allowed.")
        now = monotonic()
        queue = self.logins if scope["method"]=="POST" and scope["path"].rstrip("/") in ("/api/session","/api/policy") else self.calls
        cap = 10 if queue is self.logins else self.cfg.requests_per_minute
        while queue and queue[0]<=now-60:
            queue.popleft()
        if len(queue)>=cap:
            return await fail(429,"Local rate limit reached. Retry in one minute.")
        queue.append(now)
        if scope["method"]=="POST" and headers.get(b"content-type",b"").split(b";")[0].lower()!=b"application/json":
            return await fail(415,"Use application/json.")
        body = bytearray()
        while True:
            event = await receive()
            if event["type"]=="http.disconnect":
                return
            if len(body)+len(event["body"])>self.cfg.max_body:
                return await fail(413,"Request too large.")
            body.extend(event["body"])
            if not event.get("more_body"):
                break
        sent = False
        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type":"http.request","body":bytes(body),"more_body":False}
        started = False
        async def protected(message):
            nonlocal started
            if message["type"]=="http.response.start":
                started = True
                message["headers"].extend([(b"cache-control",b"no-store"),(b"x-content-type-options",b"nosniff")])
            await send(message)
        try:
            await self.app(scope,replay,protected)
        except Exception:
            if not started:
                await fail(500,"Local operation failed. Retry or restart the demo.")
