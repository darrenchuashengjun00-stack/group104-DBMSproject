"""Recheck all six datasets, printing median restore ms and archive sizes."""
import sys,csv,statistics
from pathlib import Path
extra,sql,kv=map(Path,sys.argv[1:] or ['extra','results','nosql'])
rows=[]
for n in [100000,250000,500000]:
    hashes=set()
    for engine,base,logical in [('SQLite',sql,'SQL.gz'),('LMDB',kv,'CSV.gz')]:
        directory=base if n==500000 else extra/(engine+str(n))
        with (directory/'runs.csv').open() as f:
            data=list(csv.DictReader(f))
        assert len(data)==15
        for method in [logical,'Image','Replay']:
            group=[r for r in data if r['method']==method]
            assert sorted(r['trial'] for r in group)==list('12345')
            for r in group:
                hashes.add((r['base'],r['target'],r['damaged']))
                assert int(r['rows'])==n
                assert int(r['stale'])==(0 if method=='Replay' else 50000)
                assert r['recovered']==r['target' if method=='Replay' else 'base']
            ms=statistics.median(float(r['restore_s'])*1000 for r in group)
            size=statistics.median(int(r['bytes']) for r in group)
            rows.append([engine,n,method,round(ms,2),size])
    assert len(hashes)==1 and len(set(next(iter(hashes))))==3
with open('scale.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['engine','orders','method','median_restore_ms','median_bytes'])
    w.writerows(rows)
for r in rows: print(*r)
print('PASS: 90 restores at three sizes. Matching stage hashes within each size.')
