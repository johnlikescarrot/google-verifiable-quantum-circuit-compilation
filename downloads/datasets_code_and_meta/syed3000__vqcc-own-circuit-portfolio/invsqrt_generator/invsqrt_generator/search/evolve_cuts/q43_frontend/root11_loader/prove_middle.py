"""Every-HMR proof of the inverse-first clean transport with four occupied spectator rails."""
from evolution import *
def prove(tag):
    dest=HERE/tag;l=json.loads((dest/'component.json').read_text());d=(dest/'decode.kmx').read_text();e=(dest/'encode.kmx').read_text()
    own=l['C']+l['address']+[0,1];extra=[q for q in l['k']+l['numerator_spectators']if q not in (0,1)]
    pre=[f'CX q{i%2} q{q}'for i,q in enumerate(extra)]
    regs=with_registers(km.Circuit('\n'.join(pre)+'\n'+d),{'x':[km.q(w)for w in own]})
    fp=''.join(f'Z_POW q{w} {2.**(j-10):.12f}\n'for j,w in enumerate(l['r']+l['address']))
    program=Program(generated_text(regs)+fp+e+'\n'.join(pre[::-1])+'\n');assert program.modulus==2048
    root=variant.install()['root'];checker,path=root11_unit.checker(root);checker.CANDIDATE_MODULUS=2048
    co=np.load(CAMPAIGN/'root11_64_chart.npz')['coefficients'].astype(np.uint64);v=np.arange(2048,dtype=np.uint64)
    xs0=co|((v>>5)<<14);cases=[]
    for s in (0,1,2,3):
        xs=xs0|np.uint64(s<<20);cases.append(checker.prove_native_chunk(program,xs,v))
    l.update(all_hmr_transcripts_proved=True,symbolic_cases=cases,verified_root_codes=2048,asset_sha256={kind:sha256((dest/(kind+'.kmb')).read_bytes()).hexdigest()for kind in ('encode','decode')})
    (dest/'component.json').write_text(json.dumps(l,indent=2)+'\n');print('verified',len(cases),'spectator patterns;',cases[0]['HMR_variables'],'HMR variables on each input',flush=True)
if __name__=='__main__':prove(sys.argv[1])
