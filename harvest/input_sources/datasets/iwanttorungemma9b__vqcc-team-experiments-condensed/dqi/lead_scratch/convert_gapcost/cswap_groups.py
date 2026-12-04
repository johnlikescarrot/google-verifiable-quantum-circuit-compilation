import sys, lzma, collections
for name in ('convert','unconvert'):
    runs=[]; last=None; tag=[]; depth=[]
    tally=collections.Counter(); lineno=0; tagc=collections.Counter()
    cur=None
    with lzma.open(f'{name}.kmx.xz','rt') as f:
        for line in f:
            lineno+=1
            if line.startswith('INFO_TAG'):
                t=line.split('"')[1]
                if t.startswith('@enter:'): depth.append(t[7:]);
                elif t.startswith('@exit') or t.startswith('@leave'):
                    if depth: depth.pop()
                continue
            if line.startswith('CSWAP'):
                p=line.split(); c=p[1]; rest=len(p)-2
                key='/'.join(depth[-3:]) if depth else ''
                tagc[key]+=1
                if last==c and cur is not None: cur[1]+=1
                else:
                    cur=[c,1,lineno,key]; runs.append(cur); last=c
            elif line[:2] in ('CC',) or line.startswith('HMR'):
                last=None
    print('=====',name,'cswap runs',len(runs),'gates',sum(r[1] for r in runs))
    print('  ctrl count histogram (size: runs):',sorted(collections.Counter(r[1] for r in runs).items())[:40])
    print('  per tag top:')
    for k,v in tagc.most_common(16): print('   ',v,k[:90])
