#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Use the attached official score functions; never run any circuit shots."""
from pathlib import Path
import argparse
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'pkg/competition/kickmix'), str(ROOT/'pkg/competition/verifiers')]
from dqi.verify_submission_dqi import clopper_pearson_upper_bound, repetition_overhead

NOTICE="Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research."
FUSION_COST=74994.61
CHEMISTRY_COST=295813720.33
REFERENCE_PRODUCT=2076774.233715282*24439463583672.93*3355599588.3155375

def public_score(dqi_cost):
    return (REFERENCE_PRODUCT/(FUSION_COST*CHEMISTRY_COST*dqi_cost))**(1/3)

def model(q,t):
    rows=[]
    for failed in range(3):
        eps=clopper_pearson_upper_bound(failed,102400)
        r=repetition_overhead(eps)
        cost=r*q*q*t
        rows.append({'failed_shots_in_102400':failed, 'eps_plus':eps, 'R':r,
                     'modelled_DQI_cost':cost, 'modelled_public_score':public_score(cost)})
    return {'notice':NOTICE,'Q':q,'mean_T':t,'fusion_cost':FUSION_COST,
            'chemistry_cost':CHEMISTRY_COST,'rows':rows}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--q',type=int,default=889)
    p.add_argument('--t',type=float,default=382706)
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    report=model(args.q,args.t)
    print(json.dumps(report,indent=2))
    if args.out:
        args.out.write_text(json.dumps(report,indent=2)+'\n')
