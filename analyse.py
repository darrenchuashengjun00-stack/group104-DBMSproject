"""Verify both datasets and redraw the paper's chart. Python standard library."""
import csv, sys, statistics as st
from pathlib import Path
from xml.sax.saxutils import escape
sources = sys.argv[1:] or ['results','nosql']
hashes = set()
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="480" viewBox="0 0 900 480"><rect width="900" height="480" fill="white"/>']
def label(x,y,s):
    svg.append(f'<text x="{x}" y="{y}" font-family="Arial" font-size="25">{escape(s)}</text>')
label(10,35,'Median time (ms)     /     restore only vs. including verification')
summary = []
for j,source in enumerate(sources):
    rows=list(csv.DictReader((Path(source)/'runs.csv').open()))
    assert len(rows)==15
    for r in rows:
        hashes.add((r['base'],r['target'],r['damaged']))
        replay = r['method']=='Replay'
        assert r['recovered']==r['target' if replay else 'base']
        assert int(r['stale'])==(0 if replay else 50000) and int(r['rows'])==500000
    for n,m in enumerate((('SQL.gz','CSV.gz')[j],'Image','Replay')):
        data=[r for r in rows if r['method']==m]
        assert sorted(r['trial'] for r in data)==list('12345')
        save,size,restore,total=[st.median(float(r[k]) for r in data) for k in ('save_s','bytes','restore_s','verified_s')]
        times=[float(r['restore_s']) for r in data]
        engine=['SQLite','LMDB'][j]
        summary.append([engine,m,int(size),*[round(t*1000,2) for t in (save,restore,total,min(times),max(times))]])
        y=62+65*(3*j+n)
        label(10,y+26,engine+' '+m)
        for t,c in [(total,'#aed5d1'),(restore,'#164466')]:
            svg.append(f'<rect x="205" y="{y}" width="{t*245}" height="34" fill="{c}"/>')
        label(699,y+26,f'{restore*1000:.1f} / {total*1000:.1f}')
label(10,473,'Dark = restore     Light = additional checks     Scale: 0 to 2000 ms')
assert len(hashes)==1 and len(set(next(iter(hashes))))==3
with open('summary.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow('engine method bytes save_ms restore_ms verified_ms min_restore_ms max_restore_ms'.split())
    w.writerows(summary)
Path('timing.svg').write_text('\n'.join(svg+['</svg>']))
for row in summary: print(*row)
print('Cross-engine hashes agree:',*next(iter(hashes)),sep='\n')
