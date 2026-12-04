from pathlib import Path
import json,subprocess
here=Path(__file__).resolve().parent;rows=json.loads((here/'probe.json').read_text());seen={}
for row in rows:
 if not row['paid']:continue
 caches=tuple((int(k),v) for k,v in row['init'].items() if int(k)!=39 and int(v,16))
 key=row['sign'],caches,row['paid']
 if key in seen:continue
 args=[str(here/'min'),row['sign'],str(row['paid']-1),*[v for k,v in caches]]
 answer=subprocess.check_output(args,text=True).strip();seen[key]=answer
 print(row['cl'],key,answer,flush=True)
 (here/'solutions.json').write_text(json.dumps([dict(sign=f,caches=c,old=old,result=a) for (f,c,old),a in seen.items()],indent=2))
