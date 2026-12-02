import json, random, base64, uuid, sys, binascii
from datetime import datetime, UTC
from typing import Annotated
from pydantic import TypeAdapter, ValidationError, Field
random.seed(20261202)
dt = TypeAdapter(datetime); it = TypeAdapter(int)
def utc(f): return f.replace(tzinfo=UTC) if f.tzinfo is None else f.astimezone(UTC)
def r_dt(v):
    try: d = dt.validate_python(v)
    except ValidationError: return "ERR"
    try: return utc(d).isoformat()
    except OverflowError: return "500"
def r_iso(v):
    try: d = datetime.fromisoformat(v)
    except ValueError: return "ERR"
    try: return utc(d).isoformat()
    except OverflowError: return "500"
def r_b64(v):
    try: return base64.urlsafe_b64decode(v).hex()
    except (binascii.Error, ValueError): return "ERR"
def r_int(v):
    try: return str(it.validate_python(v))
    except ValidationError: return "ERR"
def r_cur(c):
    try:
        r="="*(-len(c)%4); f,i=json.loads(base64.urlsafe_b64decode(c+r)); return utc(datetime.fromisoformat(f)).isoformat()+"|"+str(uuid.UUID(i))
    except (binascii.Error, ValueError, TypeError, UnicodeDecodeError): return "422"
    except Exception: return "500"
out=[]
def add(k,v,r): out.append(k+"\t"+json.dumps(v)+"\t"+r)
fijos_dt=["2026-12-02","2026-12-02T10:00","2026-12-02 10:00:00Z","2026-12-02t10:00:00z","2026-12-02T10:00:00+05","2026-12-02T10:00:00+0530","2026-12-02T10:00:00.1234567Z","2026-12-02T10:00:60","1700000000","1700000000.5","17000000000000","-1","0","+1700000000","1e9","1700000000.","1700000000.1234567",".5","9999-12-31T23:59:59-23:59","0001-01-01T00:00:00+05:00","20000000000","20000000001","-20000000001","99999999999999999999","1700000000.9999999","-1.5","-0","00","2026","2026-12-02_10:00","2026-12-02x10:00","2026-12-02T10:00:00,5","-","+",".","+.5","-.5","1.5e3","2026-12-02T10:00:00+23:59","9223372036854775807","9223372036854775808","-9223372036854775808","253402300800","253402300799","-62135596800","-62135596801","2026-12-02T10:00Z","2024-02-29","2025-02-29"," 5","5 ","٥","2026-12-02T10:00:00.Z"]
for v in fijos_dt: add("dt",v,r_dt(v))
alf="0123456789-:T Z+.,tz_W"
for _ in range(1500):
    base=random.choice(["2026-12-02T10:00:00","2026-12-02","1700000000","20261202T100000","2026-W49-3T10:00","9999-12-31T23:59:59","0001-01-01T00:00:00"])
    s=list(base)
    for _ in range(random.randint(0,4)):
        op=random.randint(0,2); p=random.randint(0,len(s))
        if op==0: s.insert(p,random.choice(alf))
        elif op==1 and s: s.pop(min(p,len(s)-1))
        elif s: s[min(p,len(s)-1)]=random.choice(alf)
    v="".join(s)+random.choice(["","Z","+05:00","-0530","+23:59","-23:59:59","+05:30:15.5","z",".5","+00:00","+5"])
    add("dt",v,r_dt(v)); add("iso",v,r_iso(v))
fijos_iso=["2026-12-02","20261202","2026-W49-3","2026-W49","2026W49","2026W493","2026-W49-3T10","2026-12-02T10","2026-12-02T10:00:00:00","2026-12-02T10.5","2026-12-02T1000","2026-12-02T100000","2026-12-02T10000012","2026-12-02T","2026-12-02T10:00:00:+05","2026-12-02 10:00:00+05:30:15.5","2026-12-02T10:00:00-00:00","2026-12-02T10:00:00+24:00","2026-12-02T10:00:00+99","2026-12-02é10:00","2026-12-02T10:00:00Zx","2026-12-02T10:00:00z","2026120299","2026-12-0","2026-12","2026-W53","2020-W53","0001-01-01T00:00:00+00:01","9999-12-31T23:59:59-00:01","2026-12-02T10:00:00.1234567","2026-12-02T10:00:00.","2026-12-02T23:59:59.999999+23:59:59.999999"]
for v in fijos_iso: add("iso",v,r_iso(v))
for v in ["YWJj","YWJ","YW","Y","YW==","YW=x","YW=","Y===","YWJj====","Y-_W","YW JjZA","YW=Jj","YWJjZA=","YWJjZA==ZZ","=YWJj","YW=J=","YW==Jj==","Y=W=J=j=","","====","ñYWJj","Y+/W","YW!!Jj"]:
    w=v+"="*(-len(v)%4); add("b64",w,r_b64(w))
for _ in range(800):
    v="".join(random.choice("YWJjZA-_+/= !") for _ in range(random.randint(0,12)))
    add("b64",v,r_b64(v))
for v in ["5"," 5 ","5.0","5.5","+5","05","0x5","5_0","1e1","100","101","0","","٥","5.","5.00","_5","5_","5__0","-5","--5","+-5"," +5_0.0 ","5.0_0","1_0_0","\t7\n","\u00a07","\u30007"]:
    add("int",v,r_int(v))
for f in [0.0,-0.0,1.0,0.5,1e-05,0.0001,1e16,1e15,123456789012345678.0,1.5e300,-2.5e-10,0.1,1/3,100.0,12345.678,5e-324,1.7976931348623157e308]:
    add("repr",repr(f),repr(f))
def enc(o): return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
U="5e86c211-0e52-40b5-bcc5-4b8f84beaa7a"
for c in [enc(["2026-12-02T10:00:00Z",U]),enc(["2026-12-02T10:00:00Z",123]),enc(["2026-12-02",None]),enc({"2026-12-02":1,"x":2}),enc("ab"),enc(["20261202T1000","{"+U+"}"]),"a","!!!",enc([1,2]),enc(["2026-12-02T10:00:00Z",U])+"$$",enc(["2026-W49-3",U]),enc(["0001-01-01T00:00:00+05:00",U]),enc(["0001-01-01T00:00:00+05:00",5]),enc(["x",5]),enc([U]),enc(["2026-12-02T10:00:00.123456Z",U.upper()]),enc(["2026-12-02T10:00:00Z",True]),enc(["2026-12-02T10:00:00Z",[1]]),enc(["2026-12-02T10:00:00Z","urn:uuid:"+U]),"",base64.urlsafe_b64encode(json.dumps(["2026-12-02",U]).encode("utf-16")).decode(),enc({"2026-12-02":1,U:2})]:
    add("cursor",c,r_cur(c))
print("\n".join(out))
