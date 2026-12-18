"""Run in a new results directory. Python 3.10+, standard library only."""
import csv, gzip, hashlib, json, platform, sqlite3, sys, tempfile
from pathlib import Path
from time import perf_counter as clock
from statistics import median

N = int(sys.argv[2]) if len(sys.argv)>2 else 500000
assert N in (100000,250000,500000)
out = Path(sys.argv[1] if len(sys.argv)>1 else 'results')
out.mkdir(exist_ok=False)
methods = ['SQL.gz','Image','Replay']
update = 'UPDATE orders SET cents=cents+1 WHERE id<=?'
delete = 'DELETE FROM orders WHERE id%10=0'
records = []
def digest(db):
    assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
    h = hashlib.sha256()
    for row in db.execute('select * from orders order by id'):
        h.update(('%d,%d,%d\n'%row).encode())
    return h.hexdigest()

def trial(folder,r):
    live = sqlite3.connect(folder/'live.db')
    live.execute('create table orders(id integer primary key, customer integer not null, cents integer check(cents>0))')
    live.executemany('insert into orders values(?,?,?)',((i,i%25000,100+i*97%100000) for i in range(1,N+1)))
    live.execute('create index buyer on orders(customer)')
    live.commit()
    base = digest(live)
    dump, img, log = (folder/p for p in ['base.sql.gz','base.db','events.json'])
    times = {}
    for m in methods[:2][::1 if r%2 else -1]:
        start = clock()
        if m=='SQL.gz':
            with gzip.open(dump,'wt',compresslevel=6,encoding='utf8') as f:
                for line in live.iterdump():
                    f.write(line+'\n')
        else:
            dest = sqlite3.connect(img)
            live.backup(dest)
            dest.close()
        times[m] = clock()-start
    events = []
    for k in [1000,10000,50000]:
        live.execute(update,(k,))
        live.commit()
        events.append(['raise',k])
    target = digest(live)
    assert live.execute(delete).rowcount==N//10
    live.commit()
    events.append(['delete',10])
    damaged = digest(live)
    live.close()
    start = clock()
    log.write_text(json.dumps(events),encoding='ascii')
    times['Replay'] = times['Image']+clock()-start
    print('Trial',r,f'| deleted {N//10} | pre-delete SHA256',target[:16],flush=True)
    for m in methods[r%3:]+methods[:r%3]:
        path = folder/(m+'.db')
        start = clock()
        db = sqlite3.connect(path)
        if m=='SQL.gz':
            with gzip.open(dump,'rt',encoding='utf8') as f:
                db.executescript(f.read())
        else:
            src = sqlite3.connect(img)
            src.backup(db)
            src.close()
            if m=='Replay':
                for op,k in json.loads(log.read_text())[:3]:
                    assert op=='raise'
                    db.execute(update,(k,))
                db.commit()
        restore = clock()-start
        actual = digest(db)
        count,wrong = db.execute('select count(*),sum(cents != 100+id*97%100000+(id<=1000)+(id<=10000)+(id<=50000)) from orders').fetchone()
        verified = clock()-start
        assert count==N and actual==(target if m=='Replay' else base)
        assert wrong==(0 if m=='Replay' else 50000)
        size = dump.stat().st_size if m=='SQL.gz' else img.stat().st_size+(log.stat().st_size if m=='Replay' else 0)
        records.append([r,m,times[m],size,restore,verified,count,wrong,base,target,damaged,actual])
        print(f'  {m:8} {times[m]:8.4f}  {size:10}  {restore:9.4f}  {verified:9.4f}  {count}  {wrong:6}  {actual==target}',flush=True)
        if m=='Replay':
            db.execute(delete)
            db.commit()
            assert digest(db)==damaged
        db.close()
    (out/'events.json').write_bytes(log.read_bytes())

print('Python',platform.python_version(),'| SQLite',sqlite3.sqlite_version,'|',platform.platform())
print('  Method    save(s)       bytes  restore(s) verified(s)   rows   stale  target')
for r in range(1,6):
    with tempfile.TemporaryDirectory() as tmp:
        trial(Path(tmp),r)
    with (out/'runs.csv').open('w',newline='') as f:
        w = csv.writer(f)
        w.writerow('trial method save_s bytes restore_s verified_s rows stale base target damaged recovered'.split())
        w.writerows(records)
print('Median seconds: save / restore / restore including checks')
for m in methods:
    print(m,*(round(median(x[i] for x in records if x[1]==m),5) for i in (2,4,5)))
print('PASS: 15 restores and 5 over-replay controls. See runs.csv for hashes.')
