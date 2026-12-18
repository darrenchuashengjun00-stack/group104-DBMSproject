"""Additional scale and access checks. Run from the repository directory."""
from pathlib import Path
import tempfile,sys,subprocess,sqlite3,csv,lmdb
root=Path(sys.argv[1] if len(sys.argv)>1 else 'extra')
root.mkdir(exist_ok=False)
if not __debug__: raise RuntimeError('Enable assertions')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    path=Path(folder)/'test.db'
    db=sqlite3.connect(path)
    db.execute('create table orders(id integer primary key)')
    db.execute('insert into orders values(1)')
    db.commit()
    db.close()
    db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    assert db.execute('select * from orders').fetchall()==[(1,)]
    try: db.execute('delete from orders')
    except sqlite3.OperationalError as e:
        assert e.sqlite_errorcode==sqlite3.SQLITE_READONLY
        sql=str(e)
    else: raise AssertionError('unexpected write')
    db.close()
    db=sqlite3.connect(path)
    assert db.execute('select * from orders').fetchall()==[(1,)]
    assert db.execute('delete from orders').rowcount==1
    db.commit()
    assert db.execute('select count(*) from orders').fetchone()==(0,)
    db.close()
    envpath=str(Path(folder)/'store')
    env=lmdb.open(envpath)
    with env.begin(write=True) as tx: tx.put(b'1',b'order')
    env.close()
    env=lmdb.open(envpath,readonly=True)
    with env.begin() as tx: assert tx.get(b'1')==b'order'
    try:
        with env.begin(write=True) as tx: tx.delete(b'1')
    except (lmdb.ReadonlyError,lmdb.Error) as e:
        kv=str(e)
        assert any(x in kv.lower() for x in ['denied','readonly','read-only','permission'])
    else: raise AssertionError('unexpected write')
    env.close()
    env=lmdb.open(envpath)
    with env.begin(write=True) as tx:
        assert tx.get(b'1')==b'order'
        assert tx.delete(b'1')
    with env.begin() as tx: assert tx.get(b'1') is None
    env.close()
for engine,msg in [('SQLite',sql),('LMDB',kv)]:
    print(engine,'read OK | write blocked:',msg)
    print('  Record intact. Reopened writable: delete succeeded.')
(root/'access.txt').write_text('SQLite: '+sql+'\nLMDB: '+kv+'\nBoth read and writable controls passed.\n')
for n in (100000,250000):
    for engine,script in [('SQLite','benchmark.py'),('LMDB','keyvalue.py')]:
        dest=root/(engine+str(n))
        print(engine,n,'orders | running 5 trials...')
        log=subprocess.check_output([sys.executable,'-u',script,str(dest),str(n)],text=True)
        (dest/'transcript.txt').write_text(log)
        print(*log.splitlines()[-4:-1],sep=' | ')
        assert 'PASS:' in log
print('PASS: 60 additional restores, 20 over-replay controls and both access tests.')
