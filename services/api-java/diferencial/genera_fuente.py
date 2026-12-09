import json, base64, random, copy
import httpx
from app.fuente_placas import _interpretar, FuenteRespuestaInvalida, _Reintentable
random.seed(4)
def r(estado, cuerpo):
    try: return _interpretar(httpx.Response(estado, content=cuerpo))
    except FuenteRespuestaInvalida: return "INVALIDA"
    except _Reintentable: return "REINTENTO"
V={"placa":"ABC-123","marca":"M","modelo":"X","color":"rojo","tipo":"auto","requisitoria_vigente":True,
   "requisitoria":{"codigo":"R1","motivo":"m","autoridad":"a","fecha_emision":"2026-01-15"},"es_sintetico":True}
casos=[]
def add(e,b): casos.append((e,b))
add(200,json.dumps(V).encode())
w=copy.deepcopy(V); w["requisitoria_vigente"]=False; w["requisitoria"]=None; add(200,json.dumps(w).encode())
vals=[None,True,False,0,1,1.0,2,"x","",[],{},"2026-01-15","20260115","2026-W03-4","2026-1-15","2026-13-01",1.5,"true"]
for k in list(V)+["extra"]:
    for v in vals:
        w=copy.deepcopy(V); w[k]=v; add(200,json.dumps(w).encode())
    w=copy.deepcopy(V); w.pop(k,None); add(200,json.dumps(w).encode())
for k in V["requisitoria"]:
    for v in vals:
        w=copy.deepcopy(V); w["requisitoria"][k]=v; add(200,json.dumps(w).encode())
    w=copy.deepcopy(V); del w["requisitoria"][k]; add(200,json.dumps(w).encode())
for b in [b"",b"null",b"[]",b"{}",b"\xef\xbb\xbf"+json.dumps(V).encode(),json.dumps(V).encode()+b" x",json.dumps(V).encode()+b"\n ",json.dumps(V).encode("utf-16"),json.dumps(V).replace('"M"',r'"\ud800"').encode(),json.dumps(V).replace('"M"',r'"\ud83d\ude00"').encode(),json.dumps(V).replace('"M"','NaN').encode(),json.dumps(V).replace('"rojo"',r'"r\u00f3jo"').encode(),json.dumps(V).replace(', "es_sintetico": true',', "es_sintetico": false, "es_sintetico": true').encode(),json.dumps(V).replace(', "es_sintetico": true',', "es_sintetico": true, "es_sintetico": false').encode(), b'{"placa":"A","placa":1}']:
    add(200,b)
for b in [b'{"codigo":"PLACA_NO_REGISTRADA","mensaje":"x"}',b'{"codigo":"ERROR_SIMULADO","mensaje":"x"}',b'{"codigo":"OTRO","mensaje":"x"}',b'{"codigo":"PLACA_NO_REGISTRADA"}',b'{"codigo":"PLACA_NO_REGISTRADA","mensaje":1}',b'',b'x',json.dumps(V).encode()]:
    add(404,b)
for e in [201,204,301,400,401,403,418,422,499,500,502,503,599,600]:
    add(e,json.dumps(V).encode())
for e,b in casos:
    print("fuente\t"+json.dumps(str(e)+":"+base64.b64encode(b).decode())+"\t"+r(e,b))
