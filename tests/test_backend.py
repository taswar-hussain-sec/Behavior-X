"""Synthetic, explicitly consented local fixtures. Never use research rows."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from uuid import uuid4

import numpy as np
from fastapi.testclient import TestClient
from sqlalchemy import select,func,update
from sqlalchemy.orm import Session

from backend.main import create_app,Settings
from backend.models import Base,Challenge,Progress,Template
from backend.prompts import SENTENCES
from backend.services.machine import startup
from ml.config import REPORTS
from ml.features.timing import live
from ml.inference.verify import verify

BASE = "http://127.0.0.1:8000"


def fixture(profile_id,challenge_id,i=0,slow=False):
    steps = (np.arange(49)*7+i)%31+(440 if slow else 106)
    press = np.r_[0,steps.cumsum()]
    release = press+(np.arange(50)*11+i)%39+(270 if slow else 83)
    release[0] = press[1]+400
    return dict(profile_id=profile_id,challenge_id=challenge_id,unit="ms",press=press.tolist(),
                release=release.tolist(),interrupted=False,text_matches=True)


class Backend(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.local = Path(self.tmp.name)
        self.open()

    def open(self):
        self.app = create_app(Settings(local=self.local))
        self.client = TestClient(self.app,base_url=BASE).__enter__()
        self.addCleanup(self.close,self.client)
        self.key = (self.local/"operator.key").read_text().strip()
        self.login()

    def close(self,client):
        if client is not None and not client.is_closed:
            client.__exit__(None,None,None)
            client.close()

    def login(self):
        response = self.client.post("/api/session",json=dict(key=self.key))
        self.assertEqual(response.status_code,201)
        self.client.headers["Authorization"]="Bearer "+response.json()["token"]

    def post(self,path,code=200,**payload):
        r = self.client.post("/api/"+path,json=payload)
        self.assertEqual(r.status_code,code,r.text)
        return r.json()

    def create(self):
        self.uid = self.post("profiles",201,name="Fixture",consent=True)["profile_id"]
        self.target = {"profile_id":self.uid}
        return self.target

    def issue(self,purpose="enroll"):
        return self.post("challenges",201,**self.target,purpose=purpose)

    def start(self):
        self.create()
        self.eid = self.post("enrollment/start",**self.target)["enrollment_id"]
        return dict(**self.target,enrollment_id=self.eid)

    def enroll(self):
        ref = self.start()
        self.prompts = set()
        vectors = []
        for i in range(5):
            prompt = self.issue()
            self.prompts.add(prompt["sentence"])
            data = fixture(self.uid,prompt["challenge_id"],i)
            vectors.append(live(data["press"],data["release"]))
            self.assertEqual(self.post("enrollment/attempt",**data)["count"],i+1)
        self.assertEqual(len(self.prompts),5)
        self.assertTrue(self.post("enrollment/complete",**ref)["enrolled"])
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",RuntimeWarning)
            center = np.nanmedian(vectors,0)
            mad = np.nanmedian(abs(np.array(vectors)-center),0)
        mad[np.isfinite(vectors).sum(0)<2] = np.nan
        self.profile = np.r_[center,mad]
        with Session(self.app.state.engine) as db:
            values = db.get(Template,self.uid).values
            self.assertEqual(len(values),116)
            self.assertIn(None,values)
            np.testing.assert_allclose(np.array(values,float),self.profile,equal_nan=True)
            self.assertIsNone(db.get(Progress,self.uid))

    def test_policy_points_and_boundaries(self):
        from math import nextafter, inf
        from hashlib import sha256
        from backend.config import MODEL_HASH, THRESHOLD
        from backend.policy import decide
        self.assertEqual(sha256(Settings().model.read_bytes()).hexdigest(), MODEL_HASH)
        points = self.app.state.metrics["operating_points"]
        original = json.loads((REPORTS/"training/xgb7.json").read_text())["validation"]["points"]
        for mode, name in (("balanced","balanced"), ("security","far5")):
            for field in ("threshold","far","frr"):
                self.assertEqual(points[mode][field], original[name][field])
            threshold = points[mode]["threshold"]
            self.assertTrue(decide(threshold, threshold))
            self.assertFalse(decide(nextafter(threshold,-inf), threshold))
            self.assertTrue(decide(nextafter(threshold,inf), threshold))
        self.assertEqual(self.app.state.bundle["threshold"], THRESHOLD)
        self.assertEqual(points["balanced"]["threshold"], THRESHOLD)
        for score in (.1545,.5208,.6521,.6964,.7194,.8007,.9121,.9293):
            with self.subTest(score=score):
                self.assertEqual(decide(score,points["security"]["threshold"]),score in (.8007,.9121,.9293))

    def test_operator_policy_lock(self):
        from unittest.mock import patch
        self.enroll()
        first = self.issue("verify")
        self.assertEqual(first["policy"],"security")
        self.post("policy",403,policy="balanced",key="x"*40)
        self.post("policy",422,policy="balanced",key=self.key,threshold=0)
        self.post("challenges",422,**self.target,purpose="verify",policy="balanced")
        self.post("policy",policy="balanced",key=self.key)
        self.assertEqual(self.client.get("/api/challenges",params=self.target).json(),first)
        data = fixture(self.uid,first["challenge_id"])
        self.post("verify",422,**data,threshold=0)
        self.post("verify",422,**data,policy="balanced")
        with patch("backend.services.verification.machine.match",return_value=(.6521,True,{})):
            rejected = self.post("verify",**data)
            accepted = self.post("verify",**fixture(self.uid,self.issue("verify")["challenge_id"]))
        for result, expected in ((rejected,"security"),(accepted,"balanced")):
            self.assertEqual(result["policy"],expected)
            self.assertEqual(result["policy_version"],"v1")
            self.assertEqual(result["threshold"],self.app.state.metrics["operating_points"][expected]["threshold"])
            self.assertEqual(result["accepted"],expected=="balanced")
            self.assertEqual(result["score"],.6521)
        self.login()
        self.assertEqual(self.client.get("/api/policy").json()["policy"],"security")
        self.client.delete("/api/session")
        self.post("policy",401,policy="balanced",key=self.key)
        self.close(self.client)
        self.open()
        dashboard = self.client.get("/api/dashboard").json()
        self.assertEqual((dashboard["accepted"],dashboard["rejected"]),(1,1))
        history = self.client.get("/api/history").json()["items"]
        self.assertEqual(history,dashboard["recent"])
        for row,result in zip(history,(accepted,rejected)):
            self.assertEqual(row,{k:result[k] for k in row})

    def test_pre_policy_database(self):
        import sqlite3
        from backend.config import THRESHOLD
        self.enroll()
        result = self.post("verify",**fixture(self.uid,self.issue("verify")["challenge_id"]))
        self.close(self.client)
        db = sqlite3.connect(self.local/"demo.sqlite3")
        self.addCleanup(db.close)
        with db:
            for table in ("history","challenges"):
                for column in ("policy","policy_version"):
                    db.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
            db.execute("ALTER TABLE challenges DROP COLUMN threshold")
            db.execute("UPDATE history SET threshold=?, accepted=0",(THRESHOLD,))
        self.open()
        row = self.client.get("/api/history").json()["items"][0]
        self.assertEqual((row["policy"],row["policy_version"]),("balanced","legacy"))
        self.assertFalse(row["accepted"])
        self.assertEqual(row["score"],result["score"])
        self.assertEqual(row["verification_id"],result["verification_id"])
        self.assertEqual(self.issue("verify")["policy"],"security")

    def test_real_verification_and_history(self):
        self.post("policy",policy="balanced",key=self.key)
        self.enroll()
        decisions = []
        for slow in (False,True):
            challenge = self.issue("verify")
            self.assertNotIn(challenge["sentence"],self.prompts)
            data = fixture(self.uid,challenge["challenge_id"],2,slow)
            v = live(data["press"],data["release"])
            score,accepted = verify(self.app.state.bundle,v,self.profile)
            result = self.post("verify",**data)
            self.assertAlmostEqual(result["score"],float(score[0]),places=7)
            self.assertEqual(result["accepted"],bool(accepted[0]))
            self.assertEqual(result["accepted"],result["score"]>=result["threshold"])
            self.assertNotIn("press",result)
            decisions.append(result["accepted"])
            self.post("verify",410,**data)
        dashboard = self.client.get("/api/dashboard").json()
        self.assertEqual(dashboard["attempts"],2)
        self.assertEqual(dashboard["accepted"],sum(decisions))
        self.assertEqual(dashboard["rejected"],2-sum(decisions))
        self.assertNotIn("accuracy",dashboard)
        page = self.client.get("/api/history?limit=1&offset=1").json()
        self.assertEqual(len(page["items"]),1)
        self.assertEqual(page["total"],2)
        self.assertEqual(self.client.get("/api/history?accepted=false").json()["total"],decisions.count(False))

    def test_persistence_and_deletion(self):
        self.enroll()
        self.post("verify",**fixture(self.uid,self.issue("verify")["challenge_id"]))
        self.close(self.client)
        self.open()
        self.assertTrue(self.client.get("/api/profiles/"+self.uid).json()["enrolled"])
        self.assertEqual(self.client.get("/api/history").json()["total"],1)
        self.post("enrollment/start",409,**self.target)
        ref = self.post("enrollment/start",**self.target,confirm_replace=True)
        self.assertTrue(self.post("enrollment/cancel",**self.target,enrollment_id=ref["enrollment_id"])["enrolled"])
        self.issue("verify")
        self.assertEqual(self.client.delete("/api/profiles/"+self.uid).status_code,204)
        with Session(self.app.state.engine) as db:
            for table in Base.metadata.sorted_tables:
                self.assertEqual(db.scalar(select(func.count()).select_from(table)),0)

    def test_duplicate_concurrent(self):
        self.start()
        data = fixture(self.uid,self.issue()["challenge_id"])
        with ThreadPoolExecutor(2) as pool:
            codes = list(pool.map(lambda _: self.client.post("/api/enrollment/attempt",json=data).status_code,range(2)))
        self.assertEqual(sorted(codes),[200,410])
        self.assertEqual(self.client.get(f"/api/enrollment/{self.uid}/status").json()["count"],1)

    def test_bad_inputs(self):
        self.start()
        data = fixture(self.uid,self.issue()["challenge_id"])
        for patch in (dict(unit="s"),dict(press=[0]*10),dict(press=[0]*257),
                      dict(release=data["release"][:-1]),dict(press=[1]*50),
                      dict(press=[0,7,2]+[5]*47),dict(release=[0]*50),
                      dict(typed_text="private"),
                      dict(press=[0,None]+[1]*48),dict(press=[0,1.25]+[1]*48)):
            reply = self.post("enrollment/attempt",422,**(data|patch))
            self.assertNotIn("private",str(reply))
        self.assertEqual(self.client.get(f"/api/enrollment/{self.uid}/status").json()["count"],0)
        self.post("enrollment/attempt",409,**(data|dict(challenge_id=str(uuid4()))))
        self.post("verify",409,**data)

    def test_expiration_and_restart(self):
        ref = self.start()
        self.post("enrollment/complete",409,**ref)
        first = self.issue()
        self.assertEqual(first,self.client.get("/api/challenges",params=self.target).json())
        self.issue()
        self.post("enrollment/attempt",409,**fixture(self.uid,first["challenge_id"]))
        with self.app.state.engine.begin() as db:
            db.execute(update(Challenge).values(expires=0))
        self.assertEqual(self.client.get("/api/challenges",params=self.target).status_code,410)
        self.post("enrollment/start",409,**self.target)
        self.post("enrollment/start",**self.target,restart=True)
        self.post("enrollment/cancel",409,**ref)
        with self.app.state.engine.begin() as db:
            db.execute(update(Progress).values(expires=0))
        self.post("challenges",410,**self.target,purpose="enroll")

    def test_consent_auth_and_limits(self):
        self.post("profiles",403,name="Fixture",consent=False)
        self.assertEqual(self.client.get("/api/dashboard").json()["profiles"],0)
        self.assertEqual(self.client.get("/api/profiles/"+str(uuid4())).status_code,404)
        self.assertEqual(self.client.get("/api/profiles",headers={"Origin":"https://example.org"}).status_code,403)
        self.assertEqual(self.client.post("/api/profiles",json={"name":"q"*20000}).status_code,413)
        self.client.delete("/api/session")
        self.assertEqual(self.client.get("/api/profiles").status_code,401)
        self.post("session",401,key="x"*40)
        for _ in range(8):
            self.post("session",401,key="x"*40)
        self.post("session",429,key="x"*40)

    def test_reports_and_model(self):
        self.assertEqual(self.client.get("/api/health").status_code,200)
        metrics = self.client.get("/api/model/metrics").json()
        self.assertEqual(metrics["final_test"],json.loads((REPORTS/"final_metrics.json").read_text()))
        self.assertEqual(len(metrics["validation"]),6)
        self.assertGreaterEqual(len(set(SENTENCES)),40)
        self.assertTrue(all(40<=len(t)<=80 for t in SENTENCES))
        bad = self.local/"bad"
        with self.assertRaises(FileNotFoundError):
            startup(bad)
        bad.write_bytes(b"invalid")
        with self.assertRaises(RuntimeError):
            startup(bad)

    def test_interrupt_invalidates(self):
        self.start()
        for patch in ({"text_matches":False},{"interrupted":True}):
            data = fixture(self.uid,self.issue()["challenge_id"])
            self.post("enrollment/attempt",422,**(data|patch))
            self.post("enrollment/attempt",410,**data)

    def test_session_binding(self):
        self.start()
        data = fixture(self.uid,self.issue()["challenge_id"])
        self.login()
        self.post("enrollment/attempt",410,**data)
        self.app.state.sessions.clear()
        self.assertEqual(self.client.delete("/api/profiles/"+self.uid).status_code,401)

    def test_restart_cannot_overwrite(self):
        ref = self.start()
        self.post("enrollment/attempt",**fixture(self.uid,self.issue()["challenge_id"]))
        new = self.post("enrollment/start",**self.target,restart=True)
        self.assertEqual(new["count"],0)
        self.assertNotEqual(ref["enrollment_id"],new["enrollment_id"])
        self.post("enrollment/cancel",409,**ref)
        self.post("enrollment/cancel",**self.target,enrollment_id=new["enrollment_id"])
        self.assertFalse(self.client.get("/api/profiles/"+self.uid).json()["enrolled"])

    def test_nonfinite_body_and_credentials_redacted(self):
        self.start()
        data = fixture(self.uid,self.issue()["challenge_id"])
        import json
        for special in (float("inf"),float("nan")):
            data["press"][1]=special
            r=self.client.post("/api/enrollment/attempt",content=json.dumps(data),
                               headers={"Content-Type":"application/json"})
            self.assertEqual(r.status_code,422)
            self.assertNotIn(data["challenge_id"],r.text)
        self.assertEqual(self.client.get("/api/dashboard").json()["attempts"],0)

    def test_no_research_dataset_access(self):
        import subprocess,sys
        code = """
import sys
from pathlib import Path
from ml.config import DATA
def guard(event,args):
    if event in ('open','os.listdir','os.scandir') and str(args[0]).startswith(str(DATA)):
        raise PermissionError('Research data access')
sys.addaudithook(guard)
from backend.main import create_app,Settings
from fastapi.testclient import TestClient
with TestClient(create_app(Settings(local=Path(sys.argv[1]))),base_url='http://127.0.0.1:8000') as client:
    assert client.get('/api/health').status_code==200
"""
        subprocess.run([sys.executable,"-c",code,str(self.local/"isolated")],check=True,timeout=40)
