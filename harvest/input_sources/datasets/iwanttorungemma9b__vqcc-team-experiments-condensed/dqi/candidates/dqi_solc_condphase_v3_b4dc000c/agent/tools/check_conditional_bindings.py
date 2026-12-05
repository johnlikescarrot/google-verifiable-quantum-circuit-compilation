"""Stdlib-only literal binding/unchanged-byte audit for all14 candidate cores."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def sha(raw):return hashlib.sha256(raw).hexdigest()


def normalized(text,record,old=False):
    qmap={token:f'q{i}'for i,token in enumerate(record['source'])}
    qmap.update({token:f'q{len(record["source"])+i}'for i,token in enumerate(record['clean'])})
    bmap={token:f'b{i}'for i,token in enumerate(record['mask'])}
    start=record['classical_start']if old else record['temporary_bit_start']
    def token(match):
        value=match.group()
        if value.startswith('q'):return qmap[value]
        if value in bmap:return bmap[value]
        bid=int(value[1:]);assert bid>=start
        return f'b{len(bmap)+bid-start}'
    return re.sub(r'\b[qb][0-9]+\b',token,text)


def main():
    ap=argparse.ArgumentParser(__doc__);ap.add_argument('--candidate',type=Path,required=True)
    args=ap.parse_args();root=args.candidate
    proof=json.loads((root/'proofs/phases/COMPONENT_COMPOSITION.json').read_text())
    units={row['name']:row for row in proof['rows']};rows=[]
    for group in range(1,15):
        directory=root/'proofs/groups'/f'g{group:02d}'
        manifest=json.loads((directory/'manifest.json').read_text())
        composition=json.loads((directory/'COMPOSITION.json').read_text())
        prior=json.loads((directory/'reference_COMPOSITION_CERTIFICATE.json').read_text())
        old_raw=(directory/'reference_core.kmx').read_bytes();new_raw=(directory/'core.kmx').read_bytes()
        assert sha(old_raw)==prior['core_sha256']==composition['reference_core_sha256']
        assert prior['status']=='ALL_U_PREFIX_AND_ALL_NONLINEAR_SUFFIX_GATES_CERTIFIED'
        assert sha(new_raw)==composition['core_sha256']==manifest['core_sha256']
        old=old_raw.decode().splitlines();new=new_raw.decode().splitlines();oc=nc=0
        assert len(composition['bindings'])==len(manifest['phase_records'])==4
        for binding,record in zip(composition['bindings'],manifest['phase_records']):
            assert binding['new_start']==record['start']and binding['new_end']==record['end']
            assert binding['physical_source']==record['source']and binding['physical_mask']==record['mask']
            assert old[oc:binding['old_start']]==new[nc:binding['new_start']]
            for is_old,lines,start,end in [(True,old,binding['old_start'],binding['old_end']),
                                          (False,new,binding['new_start'],binding['new_end'])]:
                key=('old_'if is_old else'new_')+record['name']if record['name']=='inverse6_phase'else('old_'if is_old else'guarded_')+record['name']
                literal=normalized('\n'.join(lines[start:end])+'\n',record,old=is_old)
                assert sha(literal.encode())==units[key]['literal_sha256'],(group,key)
            oc=binding['old_end'];nc=binding['new_end']
        assert old[oc:]==new[nc:]
        rows.append(dict(group_id=group,component_occurrences=4,unchanged_surrounding_bytes=True,new_core_sha256=sha(new_raw)))
    result=dict(status='PASS_ALL14_LITERAL_SUBSTITUTION_BINDINGS',rows=rows,
                component_occurrences=56,unchanged_core_regions=True,
                scope='New changes are literal instances of the six standalone phase proofs; all surrounding core bytes are identical to the previously certified reference.')
    (root/'proofs/LITERAL_BINDING_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))


if __name__=='__main__':main()
