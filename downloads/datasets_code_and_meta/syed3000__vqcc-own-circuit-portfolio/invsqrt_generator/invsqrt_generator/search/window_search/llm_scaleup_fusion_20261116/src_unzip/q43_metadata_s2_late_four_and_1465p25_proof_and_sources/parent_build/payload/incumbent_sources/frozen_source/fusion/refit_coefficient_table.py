# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exhaustive row-wise A/S selection against a completed full-domain D lattice.

All 8192 intercepts and all 32 parity-compatible six-bit slopes are considered
per address. The finite D acceptance lattice bounds the claim: candidates
outside its offsets are not evaluated. No circuit or loader-cost claim is made.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'

def values(A,S,v,ks,kernel='bounded',rounding_bias=16):
    if kernel=='single_round':
        return A+((S*(31-2*(v&31))+rounding_bias)//32)
    low=A&127
    for i,k in enumerate(ks):
        shift=4-i;sig=(v>>i)&1;source=S>>(shift+1)
        old=(((S>>shift)&1)*(1-sig)+((S>>(shift-1))&1)*sig) if shift else (1-sig)*(S&1)
        carry=old if not k else (source>>(k-1))&1
        mask=(1<<(7-k))-1
        value=((low>>k)+(1-2*sig)*((source>>k)+carry))&mask
        low=(low&~(mask<<k))|(value<<k)
    sig=(v>>4)&1;wrap=(((A>>6)&1)^sig)*(((low>>6)&1)^sig^1)
    high=((A>>7)+(1-2*sig)*wrap)&63
    return (high<<7)|low

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--lattice',type=Path,default=Path(__file__).parent/'search/coefficient_D_acceptance.npz')
    ap.add_argument('--ks',default='1,1,1,1,1')
    ap.add_argument('--preserve-a-bits',type=int,default=0)
    ap.add_argument('--kernel',choices=('bounded','single_round'),default='bounded')
    ap.add_argument('--rounding-bias',type=int,default=16)
    ap.add_argument('--s-modulus',type=int,default=2)
    ap.add_argument('--s-residue',type=int,default=None,help='Absent preserves the original residue per address')
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();started=time.time();ks=list(map(int,a.ks.split(',')));assert len(ks)==5
    metadata=json.loads(a.lattice.with_suffix('.json').read_text())
    assert metadata['status']=='EXACT_FULL_DOMAIN_COEFFICIENT_ACCEPTANCE_LATTICE'
    assert metadata['inputs_checked']==3133452
    assert hashlib.sha256(a.lattice.read_bytes()).hexdigest()==metadata['data_sha256']
    d=np.load(a.lattice);offsets=d['offsets'];assert np.array_equal(offsets,np.arange(offsets[0],offsets[-1]+1))
    oldA=d['original_A'];oldS=d['original_S'];oldD=d['original_D'];margins=d['minimum_margins'];fails=d['accuracy_failures'];top=d['product_top_retirement_failures']
    modes=[{'phase_mode':name,'A':[],'S':[],'D':[],'rows':[]} for name in metadata['phase_modes']]
    a_mask=(1<<a.preserve_a_bits)-1
    for address in range(128):
        residue=int(oldS[address]%a.s_modulus) if a.s_residue is None else a.s_residue
        slopes=np.arange(residue,64,a.s_modulus,dtype=np.int64)
        allA=np.tile(np.arange(8192,dtype=np.int64),len(slopes))
        allS=np.repeat(slopes,8192)
        first=address*32
        firstD=values(allA,allS,first,ks,a.kernel,a.rounding_bias);delta=firstD-oldD[first]
        possible=(delta>=offsets[0])&(delta<=offsets[-1])&((allA&a_mask)==(oldA[address]&a_mask))
        ca=allA[possible];cs=allS[possible]
        vv=np.arange(first,first+32,dtype=np.int64)
        D=values(ca[:,None],cs[:,None],vv[None,:],ks,a.kernel,a.rounding_bias)
        idx=D-oldD[vv]+(-int(offsets[0]))
        valid=np.all((idx>=0)&(idx<len(offsets)),axis=1)
        ca,cs,D,idx=ca[valid],cs[valid],D[valid],idx[valid]
        no_top=np.all(top[vv[None,:],idx]==0,axis=1)
        ca,cs,D,idx=ca[no_top],cs[no_top],D[no_top],idx[no_top]
        for mode,result in enumerate(modes):
            if not len(ca):
                result['rows'].append({'address':address,'candidate_count':0,'feasible':False});continue
            mm=np.min(margins[mode,vv[None,:],idx],axis=1)
            nf=np.sum(fails[mode,vv[None,:],idx],axis=1)
            changes=np.fromiter(((int(x)^int(oldA[address])).bit_count()+(int(y)^int(oldS[address])).bit_count() for x,y in zip(ca,cs)),int,count=len(ca))
            # Maximise worst exact margin, with few table-bit edits as a tie-break.
            best=int(np.lexsort((changes,nf,-mm))[0])
            result['A'].append(int(ca[best]));result['S'].append(int(cs[best]));result['D'].extend(map(int,D[best]))
            result['rows'].append({'address':address,'candidate_count':len(ca),'selected_A':int(ca[best]),'selected_S':int(cs[best]),
                'minimum_margin_units64':int(mm[best]),'accuracy_failures':int(nf[best]),'feasible':bool(mm[best]>0),
                'changed_table_bits':int(changes[best]),'maximum_D_difference':int(np.max(np.abs(D[best]-oldD[vv])))})
    for result in modes:
        rows=result['rows'];complete=all(r['candidate_count'] for r in rows)
        result.update(complete=complete,feasible_addresses=sum(r['feasible'] for r in rows),
            full_domain_minimum_margin_units64=min((r.get('minimum_margin_units64',-2**62) for r in rows)),
            accuracy_failures=sum(r.get('accuracy_failures',0) for r in rows) if complete else None,
            changed_A_entries=sum(int(x)!=int(y) for x,y in zip(result['A'],oldA)) if complete else None,
            changed_S_entries=sum(int(x)!=int(y) for x,y in zip(result['S'],oldS)) if complete else None,
            qualified_accuracy_model=complete and all(r['feasible'] for r in rows))
    report={'notice':NOTICE,'status':'EXHAUSTIVE_AS_ROW_SEARCH_WITHIN_D_LATTICE_MODEL_ONLY','coefficient_k_rows':dict(enumerate(ks)),
        'kernel':a.kernel,'rounding_bias':a.rounding_bias,'preserve_A_low_bits':a.preserve_a_bits,
        'S_parity_preserved':a.s_modulus%2==0 and a.s_residue is None,
        'S_modulus':a.s_modulus,'S_residue':a.s_residue,'lattice_sha256':metadata['data_sha256'],
        'A_range':[0,8191],'S_range':[0,63],'D_offsets_evaluated':[int(offsets[0]),int(offsets[-1])],
        'full_domain_inputs':3133452,'modes':modes,'seconds':time.time()-started,'official_panels_run':0}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'ks':ks,'seconds':report['seconds'],'modes':[{k:v for k,v in r.items() if k not in ('A','S','D','rows')} for r in modes]},indent=2))

if __name__=='__main__':main()
