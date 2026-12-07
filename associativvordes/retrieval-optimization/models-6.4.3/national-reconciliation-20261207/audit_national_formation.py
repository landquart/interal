#!/usr/bin/env python3
"""Independent preservation and cross-projection audit for the first reconciliation."""
import argparse, collections, json, sqlite3
from pathlib import Path

SELECTS = ('stage643_national_residual_reconciliation','stage643_national_archive_reconciliation')
def ro(p):
    return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
def audit(baseline, output, dry):
    c=ro(output)
    c.execute('attach ? as baseline',(Path(baseline).resolve().as_uri()+'?mode=ro',))
    old={x[0]:x[1] for x in c.execute("select name,sql from baseline.sqlite_schema where name not like 'sqlite_%'")}
    new={x[0]:x[1] for x in c.execute("select name,sql from main.sqlite_schema where name not like 'sqlite_%'")}
    assert set(new)-set(old)==set(SELECTS)
    assert all(new[k]==v for k,v in old.items())
    records={}
    for table, in c.execute("select name from baseline.sqlite_schema where type='table' and name not like 'sqlite_%'").fetchall():
        q='"'+table.replace('"','""')+'"'
        it=c.execute('select * from main.'+q)
        bi=c.execute('select * from baseline.'+q)
        # Exact bytewise record equality in common identical SQLite layouts,
        # not set equality that can hide duplicated rows. Order is unchanged.
        from itertools import zip_longest
        ct=0
        for a,b in zip_longest(it,bi):
            if a!=b: raise AssertionError('original data changed: '+table)
            ct+=1
        records[table]=ct
    b=json.load(open(dry))
    for k,t in zip(('residual','archives'),SELECTS):
        assert {k:json.loads(p) for k,p in c.execute('select id,payload from '+t)}==b[k]
    assert c.execute('pragma foreign_key_check').fetchall()==[]
    assert records['membership']==8200 and records['binding']==8189
    assert records['ipm_source']==23 and records['ipm_lexeme']==14440 and records['ipm_lexeme_source']==56650
    return dict(preserved_tables=records,archive_dispositions=dict(collections.Counter(
        g['disposition'] for g in b['archives'].values())),scope_summary=b['summary'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('baseline');p.add_argument('output');p.add_argument('dry')
    a=p.parse_args()
    print(json.dumps(audit(a.baseline,a.output,a.dry),sort_keys=True,ensure_ascii=False))
