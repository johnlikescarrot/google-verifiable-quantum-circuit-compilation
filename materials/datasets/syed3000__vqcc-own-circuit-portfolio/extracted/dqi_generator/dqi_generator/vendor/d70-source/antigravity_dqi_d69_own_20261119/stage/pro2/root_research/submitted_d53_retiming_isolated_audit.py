# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Run each whole arithmetic census in its own freshly configured process.

The frozen production configure owns one-emission call ledgers. No production
assertion or call ledger is reset or changed by this audit.
"""
from pathlib import Path
import argparse, io, json, random, time
import submitted_d53_retiming as A

ROOT=A.ROOT
NOTICE=Path(__file__).read_text().splitlines()[0][2:]


def small_audit(R):
    source=ROOT/'root_audits/audit_safe_local_retiming.json'
    rows=[dict(name=r['name'],input=r['input']+[97+19*i],output=r['output']+[97+19*i],axis=i&1)
          for i,r in enumerate(json.loads(source.read_text())['fixtures'])]
    bits=lambda key:R.np.asarray([[bool(v>>j&1) for v in r[key] for j in range(12)]+[bool(r['axis'])]
                                 for r in rows],dtype=bool).T
    before,middle=bits('input'),bits('output');rng=random.Random(20261116093211)
    masks=R.np.asarray([[bool(rng.getrandbits(1)) for _ in rows] for _ in range(865)],dtype=bool)
    checks=[];counts={}
    for name,enabled in (('submitted_D53',False),('D53_retimed_frame',True)):
        built=A.small(R,enabled);i,j,k=built['probe']
        phase=((middle&masks).sum(axis=0)&1).astype(bool)^(middle[i]&middle[j]&middle[k])
        for seed in (20261116093221,20261116093222):
            for stage,body,want in (('prefix',built['prefix'],middle),('return',built['circuit'],before)):
                sim=R.km.Simulator(batch_size=len(rows),seed=seed)
                sim.use_same_registers_as(built['circuit'])
                sim.write_across_shots(built['data'],before);sim.write_across_shots(built['masks'],masks);sim.do(body)
                errors=dict(values=int(R.np.count_nonzero(sim.read_across_shots(built['data'])^want)),
                    masks=int(R.np.count_nonzero(sim.read_across_shots(built['masks'])^masks)),
                    helpers=int(R.np.count_nonzero(sim.read_across_shots([R.km.q(q) for q in range(865,built['circuit'].num_qubits)]))))
                if stage=='return':errors['phase']=int(R.np.count_nonzero(sim.read_phase_flipped_across_shots()^phase))
                assert not any(errors.values()),(name,seed,stage,errors)
                checks.append(dict(version=name,seed=seed,stage=stage,**errors))
        counts[name]=dict(T=built['circuit'].operation_statistics().num_toffoli_like-1,
                         prefix_T=built['prefix'].operation_statistics().num_toffoli_like,Q=built['circuit'].num_qubits)
        if enabled:
            native=ROOT/'root_research/submitted_d53_retiming_n5.kmb'
            stream=io.BytesIO();built['circuit'].to_file(stream,format='kmb')
            assert stream.getvalue()==native.read_bytes()
    return dict(classification='MEASURED_OFFICIAL_ENGINE_CHANGED_REGION',cases=rows,HMR_seeds=2,
                counts=counts,checks=checks,native_path=str(native.relative_to(ROOT)),native_sha256=A.sha(native),
                native_bytes=native.stat().st_size,byte_reproduced=True,fixture_source_sha256=A.sha(source))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--part',choices=['native','baseline','retimed','combine'],required=True)
    args=parser.parse_args();start=time.monotonic();stem=Path(__file__).with_suffix('')
    out=Path(str(stem)+('_'+args.part if args.part!='combine' else '')+'.json');assert not out.exists()
    if args.part=='combine':
        parts={name:json.loads(Path(str(stem)+'_'+name+'.json').read_text()) for name in ('native','baseline','retimed')}
        assert all(r['source_sha256']==A.sha(__file__) for r in parts.values())
        before,after=parts['baseline']['result'],parts['retimed']['result']
        assert before['raw_whole_T']==367455 and before['Q']==after['Q']==890
        result=dict(status='PASS_ROOT_ACTUAL_D53_RETIMING_ISOLATED_CENSUSES',parts=parts,
            actual_raw_static_saving_T=before['raw_whole_T']-after['raw_whole_T'],
            no_source_or_gate_mutation=True,D53_local_and_both_windows_preserved=True,
            whole_native_emitted=False,mean_gain_not_measured=True,finish_and_MF8_not_credited=True)
    else:
        R=A.setup()
        result=small_audit(R) if args.part=='native' else A.census(R,args.part=='retimed')
    report=dict(notice=NOTICE,part=args.part,source_sha256=A.sha(__file__),
                frozen_predecessor_source_sha256=A.sha(A.__file__),result=result,seconds=time.monotonic()-start)
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(part=args.part,status='PASS',out=str(out),seconds=report['seconds'],
                         raw_T=result.get('raw_whole_T'),saving_T=result.get('actual_raw_static_saving_T'))),flush=True)


if __name__=='__main__':main()
