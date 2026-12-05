"""Read-only profile of native section tags and hashes."""
import collections, hashlib, json, sys, time
from pathlib import Path

path=Path(sys.argv[1]); dest=Path(sys.argv[2]); start=time.monotonic()
stack=[]; rows=[]; roots={}; offset=0
with path.open('rb') as f:
    for ln,line in enumerate(f,1):
        here=offset; offset+=len(line)
        if line.startswith(b'INFO_TAG'):
            tag=line.split(b'"')[1].decode()
            if tag.startswith('@enter:'):
                name=tag[7:]
                row=dict(name=name,start=ln,offset=here,T=0,exclusive_T=0,depth=len(stack))
                if not stack:
                    row['_hash']=hashlib.sha256(); roots[name]=row
                stack.append(row)
            elif tag.startswith('@exit:'):
                assert stack[-1]['name']==tag[6:]
                row=stack.pop(); row.update(end=ln,end_offset=offset)
                if not stack:
                    row['sha256']=row.pop('_hash').hexdigest()
                rows.append(row)
        if stack:
            stack[0]['_hash'].update(line)
            if line.startswith((b'CCX ',b'CCZ ',b'CSWAP ')):
                for row in stack:row['T']+=1
                stack[-1]['exclusive_T']+=1
result=dict(input=str(path),lines=ln,bytes=offset,roots=roots,rows=rows,seconds=time.monotonic()-start)
dest.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(roots=roots,seconds=result['seconds']),indent=2))
