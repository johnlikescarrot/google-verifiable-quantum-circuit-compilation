#!/usr/bin/env python3
"""Stackable elsewhere; alternative to the other two phase_c_* candidates.

Usage: python apply.py INPUT.kmb OUTPUT.kmb [--bitbase 65000]
"""
import argparse,hashlib,io,json,pathlib,re
import kickmix as km
HERE=pathlib.Path(__file__).resolve().parent
def rewrite(text,bitbase=65000):
    cfg=json.loads((HERE/'site.json').read_text());lines=text.splitlines();start=next(i for i,l in enumerate(lines) if l=='PUSH_CONDITION if b24256');depth=0;closed=0;end=None
    for i in range(start,len(lines)):
        if lines[i].startswith('PUSH_CONDITION'):depth+=1
        elif lines[i]=='POP_CONDITION':
            depth-=1
            if not depth:
                closed+=1
                if closed==2:end=i+1;break
    assert end is not None;assert hashlib.sha256(('\n'.join(lines[start:end])+'\n').encode()).hexdigest()==cfg['body_sha256'];anchors={}
    for label,anchor in cfg['anchors'].items():
        hits=[i for i in range(end,len(lines)-len(anchor)+1) if lines[i:i+len(anchor)]==anchor];assert len(hits)==1;anchors[int(label)]=hits[0]
    used=set(map(int,re.findall(r'\bb(\d+)\b',text)));assert not used&set(range(bitbase,bitbase+14));pre=[]
    for j,mask in enumerate(cfg['coefficient_masks']+cfg['constraints']):
        pre.append(f'BIT_STORE0 b{bitbase+j}');pre.extend(f'BIT_INVERT b{bitbase+j} if b{24256+k}' for k in range(19) if mask>>k&1)
    g=bitbase+12;ng=g+1;pre.append(f'BIT_STORE1 b{g}');pre.extend(f'BIT_STORE0 b{g} if b{bitbase+j}' for j in range(7,12));pre.extend([f'BIT_STORE1 b{ng}',f'BIT_INVERT b{ng} if b{g}',f'PUSH_CONDITION if b{ng}'])
    insert={}
    for line,at in anchors.items():
        body=[f'PUSH_CONDITION if b{g}']
        for j,r in enumerate(cfg['relations']):
            if r['line']!=line:continue
            for term in r['terms']:
                ws=term.split('*');assert len(ws) in (1,2);body.append(('Z ' if len(ws)==1 else 'CZ ')+' '.join('q'+w for w in ws)+f' if b{bitbase+j}')
        body.append('POP_CONDITION');insert[at]=body
    out=[]
    for i,l in enumerate(lines):
        if i==start:out.extend(pre)
        if i==end:out.append('POP_CONDITION')
        if i in insert:out.extend(insert[i])
        out.append(l)
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');p.add_argument('--bitbase',type=int,default=65000);a=p.parse_args();inp=pathlib.Path(a.input);out=pathlib.Path(a.output)
    if inp.suffix=='.kmx':text=inp.read_text()
    else:c=km.Circuit.from_file(str(inp));s=io.StringIO();c.to_file(s,format='kmx');text=s.getvalue()
    text=rewrite(text,a.bitbase)
    if out.suffix=='.kmx':out.write_text(text)
    else:km.Circuit(text).to_file(str(out),format='kmb')
