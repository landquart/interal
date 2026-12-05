"""Merge archived and supplemental national handoff layers without certification."""
import argparse, base64, collections, gzip, hashlib, json, pathlib, shutil, sqlite3

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read_rows(p): return [json.loads(x) for x in gzip.decompress(base64.b64decode(p.read_bytes())).splitlines()]
def dump(p,x): p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def merge(archive, supplement, out):
    out.mkdir(parents=True,exist_ok=True)
    dst=out/'national-combined-staging.sqlite'
    shutil.copyfile(supplement,dst)
    a=read_rows(archive)
    c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on')
    def rows(t):return set(c.execute('select * from '+t))
    names=['model','lexeme','candidate','candidate_membership','candidate_sense','residual','experimental_supersession','conditional_review']
    before={n:rows(n) for n in names}
    scope={r[2] for r in before['candidate_membership']}
    residual={r[0] for r in before['residual']}
    assert len({r['scope'] for r in a})==len(a)
    assert not {r['scope'] for r in a}&(scope|residual), 'scope overlap must be adjudicated explicitly'
    assert not scope&residual
    lex=dict(before['lexeme'])
    c.execute('create table archive_binding(membership_id text primary key, model_id text, lexeme_id text, sense_id text not null, source_payload text not null, foreign key(model_id,lexeme_id,membership_id) references candidate_membership(model_id,lexeme_id,membership_id), foreign key(model_id,lexeme_id,sense_id) references candidate_sense(model_id,lexeme_id,sense_id))')
    for r in sorted(a,key=lambda r:r['scope']):
        m,l,s,q=r['documented_model'],r['lexeme'],r['sense'],r['scope']
        assert m.startswith('stage643:model:') and r['language'] in {'en','de','ru'}
        assert r['global_representative_certified'] is False
        assert l not in lex or lex[l]==r['word'], 'lexeme identity collision'
        lex[l]=r['word']
        for table,values in [('model',(m,)),('lexeme',(l,r['word'])),('candidate',(m,l)),('candidate_membership',(m,l,q)),('candidate_sense',(m,l,s))]:
            c.execute('insert or ignore into '+table+' values('+','.join('?'*len(values))+')',values)
        c.execute('insert into archive_binding values(?,?,?,?,?)',(q,m,l,s,json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))))
    for q,old,new,l,s,h in before['experimental_supersession']:
        assert c.execute('select model_id,lexeme_id from candidate_membership where membership_id=?',(q,)).fetchall()==[(new,l)]
        assert (new,l,s) in rows('candidate_sense')
    after={n:rows(n) for n in names}
    assert all(before[n]<=after[n] for n in names)
    assert all(before[n]==after[n] for n in ['residual','experimental_supersession','conditional_review'])
    assert len(after['candidate_membership'])==len(before['candidate_membership'])+len(a)
    assert len({r[2] for r in after['candidate_membership']})==len(after['candidate_membership'])
    assert c.execute('pragma integrity_check').fetchall()==[('ok',)]
    assert not c.execute('pragma foreign_key_check').fetchall()
    c.commit()
    buckets=[]
    for (m,) in sorted(after['model']):
        candidates=[]
        for l,word in c.execute('select candidate.lexeme_id,lexeme.word from candidate join lexeme on lexeme.id=candidate.lexeme_id where model_id=? order by candidate.lexeme_id',(m,)):
            memberships=[r[0] for r in c.execute('select membership_id from candidate_membership where model_id=? and lexeme_id=? order by membership_id',(m,l))]
            senses=[r[0] for r in c.execute('select sense_id from candidate_sense where model_id=? and lexeme_id=? order by sense_id',(m,l))]
            candidates.append(dict(lexeme_id=l,word=word,membership_ids=memberships,sense_ids=senses))
        buckets.append(dict(model_id=m,candidates=candidates,global_representative_certified=False,frequency_replay_required=True))
    raw=''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in buckets).encode()
    (out/'combined-competitors.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    c.close()
    receipt=dict(schema='stage643-national-combined-handoff-v1',archive_sha256=digest(archive),supplement_sha256=digest(supplement),archive_rows=len(a),scope_overlap=0,before={n:len(v) for n,v in before.items()},after={n:len(v) for n,v in after.items()},language_pairs=dict(sorted(collections.Counter(m.split(':')[3] for m,l in after['candidate']).items())),archive_model_frontier_status=dict(collections.Counter(r['current_observed_frontier']['status'] for r in a)),archive_previous_working_representatives=sum(r['working_representative'] is not None for r in a),global_certified_representatives=0,sqlite_integrity='ok',foreign_key_violations=0,full_canonical_sqlite_replay=False,production_changed=False,output_sha256={f:digest(out/f) for f in ['national-combined-staging.sqlite','combined-competitors.jsonl.gz']})
    dump(out/'receipt.json',receipt)
    return receipt
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=pathlib.Path);p.add_argument('supplement',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();print(json.dumps(merge(a.archive,a.supplement,a.out),ensure_ascii=False,indent=2))
