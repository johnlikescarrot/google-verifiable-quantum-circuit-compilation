# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Exact last-AND synthesis with a fixed prefix and optional retired-coordinate recoding."""
from pathlib import Path
import argparse,json,time
import minand_rref as sat

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--tt',type=Path,required=True);ap.add_argument('--form',type=Path,required=True);ap.add_argument('--prefix',type=int,required=True);ap.add_argument('--seconds',type=float,default=30);ap.add_argument('--retire');ap.add_argument('--partner');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    table=json.loads(a.tt.read_text());old=json.loads(a.form.read_text());names=[x for x in table['inputs'] if x!=a.retire];n=len(names);on=len(old['inputs']);prefix=[]
    for g in old['gates'][:a.prefix]:
        item={}
        for side in ('left','right'):
            terms=[]
            for i in g[side]:
                if i<on:
                    name=old['inputs'][i]
                    if name!=a.retire:terms.append(names.index(name))
                else:terms.append(n+i-on)
            assert terms;item[side]=terms
        prefix.append(item)
    rows=[]
    for row in table['rows']:
        values=dict(zip(table['inputs'],row));truth=row[-1]
        if a.partner:values[a.partner]^=values[a.retire]
        vals=[values[name] for name in names]
        for g in prefix:
            l=r=0
            for i in g['left']:l^=vals[i]
            for i in g['right']:r^=vals[i]
            vals.append(l&r)
        rows.append(vals+[truth])
    augmented=names+[f'prefix_{i}' for i in range(a.prefix)]
    result=sat.synthesize(augmented,rows,1,seconds=a.seconds,threads=1,helpers=0)
    if result['status']=='SAT':
        result['inputs']=names;result['gates']=prefix+result['gates'];result['k']=len(result['gates'])
        # Indices already use the complete prefix-variable ordering.
        result['outputs']=[dict(name=table.get('outputs',['f'])[0],**result['output'])]
        original_rows=[]
        for row in table['rows']:
            values=dict(zip(table['inputs'],row))
            if a.partner:values[a.partner]^=values[a.retire]
            original_rows.append([values[name] for name in names]+[row[-1]])
        sat.check(result,original_rows);result['text']=sat.pretty(result)
    result.update(table=str(a.tt),prefix_source=str(a.form),prefix_gates=a.prefix,retired_coordinate=a.retire,parity_partner=a.partner)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
