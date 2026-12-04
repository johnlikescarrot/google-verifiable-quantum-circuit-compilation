# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Trade two decoder helpers for reversible dirty-bit compute/use/uncompute pairs."""
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime/tools'))
from decoder_reorder import program,single
from resynth_seg import frame

def dirty_program(form,target,helpers,bit,displaced,dirty='q0'):
    names,gates,out=single(form);n=len(names)
    feeds=sorted({x-n for g in gates for x in g['left']+g['right'] if x>=n})
    assert displaced in feeds and n+displaced not in out['terms']
    assert dirty not in names and dirty!=target
    hw={g:helpers[i] for i,g in enumerate(g for g in feeds if g!=displaced)};hw[displaced]=dirty
    body=[]
    def wire(i):return names[i] if i<n else hw[i-n]
    def product(L,R,tgt,kind='CCX'):
        i,j,cxs,extra=frame(L,R)
        body.extend('CX %s %s'%c for c in cxs)
        body.append('%s %s %s%s'%(kind,i,j,' '+tgt if tgt is not None else ''))
        body.extend('CX %s %s'%c for c in reversed(cxs))
        body.extend(('CX %s %s'%(w,tgt)) if tgt is not None else ('Z '+w) for w in extra)
    def emit(g,tgt):product([wire(i) for i in gates[g]['left']],[wire(i) for i in gates[g]['right']],tgt)
    if out['constant']:body.append('X '+target)
    body.extend('CX %s %s'%(names[i],target) for i in out['terms'] if i<n)
    for g in range(len(gates)):
        emit(g,hw[g] if g in feeds else target)
        if g in feeds and n+g in out['terms']:body.append('CX %s %s'%(hw[g],target))
        if g not in feeds:
            dep=n+displaced
            inleft=dep in gates[g]['left'];inright=dep in gates[g]['right']
            if inleft or inright:
                assert inleft!=inright and g==len(gates)-1
                emit(displaced,dirty)
                opposite=gates[g]['right'] if inleft else gates[g]['left']
                product([dirty],[wire(i) for i in opposite],target)
    for g in reversed([g for g in feeds if g!=displaced]):
        body.append('HMR %s %s'%(hw[g],bit));body.append('PUSH_CONDITION if '+bit)
        product([wire(i) for i in gates[g]['left']],[wire(i) for i in gates[g]['right']],None,'CZ')
        body.append('POP_CONDITION')
    return body

def main():
    source=HERE/'rebuilt_t17/t17.kmx';text=source.read_text();records=[]
    for role,target,helpers,bit,displaced in [('a0','q13',['q8','q11'],'b239',1),('v9','q8',['q10'],'b1',0)]:
        name='form_b6_a0_k3_h2_s1.json' if role=='a0' else 'form_b6_v9_k2_h1_s1.json'
        form=json.loads((HERE/'runtime/runs/v9end'/name).read_text())
        old,_=program(form,target,helpers,bit);new=dirty_program(form,target,[h for i,h in enumerate(helpers) if i!=displaced],bit,displaced)
        old='\n'.join(old);new='\n'.join(new);assert text.count(old)==1,(role,text.count(old))
        text=text.replace(old,new);records.append({'role':role,'old_CCX':old.count('CCX'),'new_CCX':new.count('CCX'),'extra_Toffolis':2})
    out=HERE/'search/t17_dirty45.kmx';out.write_text(text)
    (HERE/'search/t17_dirty45.json').write_text(json.dumps({'status':'NATIVE_TEXT_CANDIDATE_NOT_PROVED','source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'rewrites':records,'text_sha256':hashlib.sha256(text.encode()).hexdigest()},indent=2))
    print(records,flush=True)
if __name__=='__main__':main()
