"""LMDB counterpart. Install requirements.txt first."""
import csv, gzip, hashlib, json, platform, shutil, struct, sys, tempfile
from pathlib import Path
from time import perf_counter as clock
from statistics import median
import lmdb

N = int(sys.argv[2]) if len(sys.argv)>2 else 500000
assert N in (100000,250000,500000)
out = Path(sys.argv[1] if len(sys.argv)>1 else 'kv')
out.mkdir(exist_ok=False)
methods = ['CSV.gz','Image','Replay']
records = []
key = struct.Struct('>I')
value = struct.Struct('>II')
def open_db(path):
    return lmdb.open(str(path),map_size=128*1024*1024)
def scan(db):
    with db.begin() as tx:
        for k,v in tx.cursor():
            yield key.unpack(k)[0],*value.unpack(v)
def digest(db):
    h = hashlib.sha256()
    for row in scan(db):
        h.update(('%d,%d,%d\n'%row).encode())
    return h.hexdigest()
def apply(db,events):
    with db.begin(write=True) as tx:
        for op,n in events:
            if op=='raise':
                for i in range(1,n+1):
                    k = key.pack(i)
                    c,a = value.unpack(tx.get(k))
                    tx.put(k,value.pack(c,a+1))
            else:
                assert op=='delete'
                for i in range(n,N+1,n):
                    assert tx.delete(key.pack(i))
def trial(folder,r):
    live = open_db(folder/'live')
    with live.begin(write=True) as tx:
        for i in range(1,N+1):
            tx.put(key.pack(i),value.pack(i%25000,100+i*97%100000),append=True)
    base = digest(live)
    dump,img,log = (folder/p for p in ['base.csv.gz','image','events.json'])
    img.mkdir()
    times = {}
    for m in methods[:2][::1 if r%2 else -1]:
        start = clock()
        if m=='CSV.gz':
            with gzip.open(dump,'wt',compresslevel=6,encoding='ascii',newline='') as f:
                csv.writer(f).writerows(scan(live))
        else:
            live.copy(str(img))
        times[m] = clock()-start
    events = []
    for k in [1000,10000,50000]:
        apply(live,[['raise',k]])
        events.append(['raise',k])
    target = digest(live)
    events.append(['delete',10])
    apply(live,events[-1:])
    damaged = digest(live)
    live.close()
    start = clock()
    log.write_text(json.dumps(events),encoding='ascii')
    times['Replay'] = times['Image']+clock()-start
    print('Trial',r,f'| deleted {N//10} | pre-delete SHA256',target[:16],flush=True)
    for m in methods[r%3:]+methods[:r%3]:
        path = folder/('restored-'+m)
        start = clock()
        if m=='CSV.gz':
            db = open_db(path)
            with gzip.open(dump,'rt',encoding='ascii',newline='') as f, db.begin(write=True) as tx:
                for row in csv.reader(f):
                    i,c,a = map(int,row)
                    tx.put(key.pack(i),value.pack(c,a),append=True)
        else:
            shutil.copytree(img,path)
            db = open_db(path)
            if m=='Replay':
                apply(db,json.loads(log.read_text())[:3])
        restore = clock()-start
        actual = digest(db)
        count = db.stat()['entries']
        wrong = sum(a != 100+i*97%100000+(i<=1000)+(i<=10000)+(i<=50000) for i,c,a in scan(db))
        verified = clock()-start
        assert count==N and actual==(target if m=='Replay' else base)
        assert wrong==(0 if m=='Replay' else 50000)
        size = dump.stat().st_size if m=='CSV.gz' else (img/'data.mdb').stat().st_size+(log.stat().st_size if m=='Replay' else 0)
        records.append([r,m,times[m],size,restore,verified,count,wrong,base,target,damaged,actual])
        print(f'  {m:8} {times[m]:8.4f}  {size:10}  {restore:9.4f}  {verified:9.4f}  {count}  {wrong:6}  {actual==target}',flush=True)
        if m=='Replay':
            apply(db,events[-1:])
            assert digest(db)==damaged
        db.close()
    (out/'events.json').write_bytes(log.read_bytes())

print('Python',platform.python_version(),'| py-lmdb',lmdb.__version__,'| LMDB',lmdb.version(),'|',platform.system())
print('  Method    save(s)       bytes  restore(s) verified(s)   rows   stale  target')
for r in range(1,6):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        trial(Path(tmp),r)
    with (out/'runs.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow('trial method save_s bytes restore_s verified_s rows stale base target damaged recovered'.split())
        w.writerows(records)
print('Median seconds: save / restore / restore including checks')
for m in methods:
    print(m,*(round(median(x[i] for x in records if x[1]==m),5) for i in (2,4,5)))
print('PASS: 15 restores and 5 over-replay controls. See runs.csv for hashes.')


