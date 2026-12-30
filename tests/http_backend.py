"""Opt-in real loopback check. Uses an ephemeral port and a temporary SQLite database."""
import json
import socket
from threading import Thread
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from urllib.request import Request,urlopen
from urllib.error import HTTPError

import uvicorn
from backend.main import create_app,Settings
from tests.test_backend import fixture
from ml.inference.verify import verify
from ml.features.timing import live
from backend.models import Template
from sqlalchemy.orm import Session


def exercise(base,app,local):
    headers = {"Content-Type":"application/json"}
    calls = 0

    def request(path,body=None,method=None,status=200):
        nonlocal calls
        req = Request(base+path,None if body is None else json.dumps(body).encode(),headers,method=method)
        try:
            response = urlopen(req,timeout=5)
        except HTTPError as exc:
            response = exc
        with response:
            assert response.status==status,(path,response.status)
            calls += 1
            return json.loads(response.read()) if status!=204 else None

    print(request("/api/health"))
    assert "paths" in request("/openapi.json")
    request("/api/profiles",status=401)
    login = request("/api/session",{"key":(local/"operator.key").read_text().strip()},status=201)
    headers["Authorization"]="Bearer "+login["token"]
    created = request("/api/profiles",{"name":"Loopback fixture","consent":True},status=201)
    target = {"profile_id":created["profile_id"]}
    run = request("/api/enrollment/start",target)
    for i in range(5):
        prompt = request("/api/challenges",target|{"purpose":"enroll"},status=201)
        data = fixture(created["profile_id"],prompt["challenge_id"],i)
        status = request("/api/enrollment/attempt",data)
        assert status["count"]==i+1
        request("/api/enrollment/attempt",data,status=410)
    done = request("/api/enrollment/complete",target|{"enrollment_id":run["enrollment_id"]})
    assert done["enrolled"]
    with Session(app.state.engine) as db:
        profile = db.get(Template,created["profile_id"]).values
    print("Enrollment completed",done["count"])
    for slow in (False,True):
        prompt = request("/api/challenges",target|{"purpose":"verify"},status=201)
        data = fixture(created["profile_id"],prompt["challenge_id"],2,slow)
        result = request("/api/verify",data)
        scores,_ = verify(app.state.bundle,live(data["press"],data["release"]),profile)
        assert result["score"]==float(scores[0]) and result["accepted"]==(result["score"]>=prompt["threshold"])
        assert result["threshold"]==prompt["threshold"] and result["policy"]=="security"
        print({k:result[k] for k in ("accepted","score","threshold","model","duration_ms","message")})
    dashboard = request("/api/dashboard")
    assert dashboard["attempts"]==2
    assert request("/api/history?limit=1&offset=1")["total"]==2
    request("/api/profiles/"+created["profile_id"],method="DELETE",status=204)
    print(request("/api/dashboard"))
    print(calls,"real HTTP requests passed")


def main():
    with TemporaryDirectory() as tmp,socket.socket() as sock:
        local = Path(tmp)
        sock.bind(("127.0.0.1",0))
        app = create_app(Settings(local=local))
        server = uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",access_log=False,log_level="error"))
        worker = Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
        worker.start()
        try:
            deadline = monotonic()+20
            while not server.started and worker.is_alive() and monotonic()<deadline:
                sleep(.05)
            assert server.started
            exercise(f"http://127.0.0.1:{sock.getsockname()[1]}",app,local)
        finally:
            server.should_exit = True
            worker.join(10)


if __name__=="__main__":
    main()
