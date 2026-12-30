from fastapi import HTTPException
from ml.features.timing import live


def extract(body):
    d,u = body.press,body.release
    if len(d)!=len(u) or d[0]!=0 or any(a>b for a,b in zip(d,d[1:])):
        raise HTTPException(422,"Use matched events in press order, starting at zero milliseconds.")
    if any(b<a for a,b in zip(d,u)) or max(u)==0:
        raise HTTPException(422,"Release each key after pressing it and try again.")
    return live(d,u)
