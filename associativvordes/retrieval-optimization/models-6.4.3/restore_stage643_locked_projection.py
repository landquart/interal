#!/usr/bin/env python3
"""Restore the verified scope→model projection; not the byte-identical upstream DB.
Preserve incomplete evidence and the rival horizon; no production writes.
"""
import argparse, base64, collections, gzip, hashlib, json, os, sqlite3, tempfile
from pathlib import Path

LOCK = {
    'base': '3c06ca8e9b142f756f07040b41b7d246e566ad7e74cf67e06e4c6a29601fd58c',
    'owner_base': 'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1',
    'serial-graph-manifest.json.gz.b64.txt': '2be909f1eed6285a76917b58d0a6d762c18ce3aa06f89ccdb903eaaa68f94d6e',
    'reviewed-anchor-delta1.jsonl.gz.b64.txt': '6400796d4380200ec7825127b2c0df8c43b41a526a4f4d9a420a51fda6edf0af',
    'reviewed-anchor-delta2.jsonl.gz.b64.txt': '2a2d48310466f4d71d3f6c063574b6b7a5eafcadfdd8a1a54d8fe183db2f4fc5',
    'mass-documentary-delta.jsonl.gz': '8b1612757efa1459fc9290253fc9a2c37bca0ef5fc1b5ec07e11a2744a093638',
    'owner-model-review.jsonl.gz': '71023b6ea87fccc79ece143b042411f58de38470ab9911c3ee30d0dec8115e89',
}

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def canon(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)

def require(condition, label):
    if not condition:
        raise ValueError(label)

def read_batch(path):
    body = path.read_bytes()
    if path.suffix == '.txt':
        body = base64.b64decode(b''.join(body.split()), validate=True)
    raw = gzip.decompress(body)
    serial = path.name.startswith('serial-')
    require(hashlib.sha256(raw if serial else body).hexdigest() == LOCK[path.name], path.name)
    return json.loads(raw) if serial else [json.loads(line) for line in raw.splitlines()]

def ro(path):
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1', uri=True)

def main(base, owner, out):
    require(not out.exists(), str(out))
    require(sha(base) == LOCK['base'] and sha(owner) == LOCK['owner_base'], 'SQLite lock mismatch')
    directory = Path(__file__).parent
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        temp = Path(temp)/'result'
        temp.mkdir()
        src, auth = ro(base), ro(owner)
        target = temp/'index.sqlite'
        dst = sqlite3.connect(target)
        src.backup(dst)
        dst.execute('pragma foreign_keys=on')
        dst.execute('create table restored_binding_provenance (scope text primary key references binding(membership_id), packet text not null, packet_sha256 text not null, payload_detail text not null)')
        dst.execute('create table owner_model_resolution(scope text primary key,status text not null,canonical_binding text references binding(membership_id),payload text not null)')
        protected = {row[0] for row in dst.execute('select id from residual')}
        profiles = {i: (language, word, lo, hi, json.loads(payload)['typed_frequency'])
                    for i, language, word, lo, hi, payload in dst.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme')}
        authorized = set(dst.execute("select id,lexeme_id from ipm_scope where kind in ('admitted_unbound','owner')"))
        counts = {}
        for packet in list(LOCK)[2:]:
            rows = read_batch(directory/packet)
            staged = {r['scope']: r for r in rows}
            require(len(staged)==len(rows), 'duplicate packet scope')
            count = collections.Counter()
            while staged:
                resolved = []
                for i, r in sorted(staged.items()):
                    l, fam, lang, sense, word = (r[x] for x in ('lexeme','family','language','sense','word'))
                    p = r.get('parent_membership_id')
                    if p in staged:
                        continue
                    require(i not in protected and (i,l) in authorized, 'scope not eligible: '+i)
                    require(profiles[l][:2] == (lang,word), 'lexical identity: '+i)
                    require(not r.get('membership_changed') and not r.get('frequency_transferred'), 'invalid transfer: '+i)
                    mid = r.get('documented_model')
                    status = r.get('review_status')
                    if status:
                        row = auth.execute('select decision_id,family_id,language,word,lexeme_id,sense_id,payload from owner_confirmed_membership where id=?',(i,)).fetchone()
                        require(row and row[:6]==(r['owner_decision_id'],fam,lang,word,l,sense) and json.loads(row[6])==r['original_owner_membership'], 'owner scope drift '+i)
                        decision = auth.execute('select status,payload from owner_decision where id=?',(row[0],)).fetchone()
                        require(decision and decision[0]=='eligible' and json.loads(decision[1])==r['owner_decision'], 'owner decision drift '+i)
                    if status=='reviewed_source_disagreement':
                        require(not mid and len(r.get('alternative_models',[]))==2, 'missing conflict evidence')
                        dst.execute('insert into owner_model_resolution values(?,?,?,?)',(i,status,None,canon(r)))
                        count[status]+=1
                    elif status=='existing_binding_alias':
                        dup = dst.execute('select m.lexeme_id,m.sense_id,m.family,m.language,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(r['alias_target'],)).fetchone()
                        require(dup==(l,sense,fam,lang,mid), 'alias drift '+i)
                        dst.execute('insert into owner_model_resolution values(?,?,?,?)',(i,status,r['alias_target'],canon(r)))
                        count[status]+=1
                    else:
                        component=r.get('documented_first_component')
                        require(mid and component, 'model proof missing '+i)
                        require('first_component_proven' not in r or r['first_component_proven'], 'model proof rejected '+i)
                        if packet.startswith('serial-'):
                            parent=dst.execute('select m.lexeme_id,m.sense_id,m.family,m.language,b.model_id,json_extract(m.payload,\'$.documented_first_component\') from membership m join binding b on m.id=b.membership_id where m.id=?',(p,)).fetchone()
                            require(parent==(r['parent_lexeme_id'],r['parent_sense_id'],fam,lang,mid,component),'serial parent drift '+i)
                        dst.execute('insert or ignore into model values(?,?,?,?)',(mid,fam,lang,canon({'id':mid,'family':fam,'language':lang,'prior_frontier':None,'global_representative_certified':False})))
                        require(dst.execute('select family,language from model where id=?',(mid,)).fetchone()==(fam,lang),'model scope drift '+i)
                        dst.execute('insert or ignore into lexical_identity values(?,?,?)',(l,lang,word))
                        require(dst.execute('select language,word from lexical_identity where id=?',(l,)).fetchone()==(lang,word),'lexeme collision '+i)
                        dst.execute('insert into membership values(?,?,?,?,?,?)',(i,l,sense,fam,lang,canon(r)))
                        dst.execute('insert into binding values(?,?,?,?,?)',(i,mid,*profiles[l][2:]))
                        dst.execute("insert into ipm_scope values('binding',?,?)",(i,l))
                        dst.execute('insert into restored_binding_provenance values(?,?,?,?)',(i,packet,LOCK[packet],'locked_scope_projection' if packet.startswith('serial-') else 'full_delta_row'))
                        if status:
                            dst.execute('insert into owner_model_resolution values(?,?,?,?)',(i,status,i,canon(r)))
                        count['bindings']+=1
                    resolved.append(i)
                require(resolved, 'cyclic serial parent dependencies')
                for i in resolved:
                    del staged[i]
            counts[packet]=dict(count)
        dst.executemany('update binding set F_lower=?,F_upper=?,typed_frequency=? where membership_id=?',
                       [(*profiles[l][2:],i) for i,l in dst.execute('select id,lexeme_id from membership')])
        dst.commit()
        require(dst.execute('pragma integrity_check').fetchall()==[('ok',)] and not dst.execute('pragma foreign_key_check').fetchall(),'integrity')
        tables=('intake_identity','residual','archive_group','ipm_source','ipm_spelling','ipm_lexeme','ipm_lexeme_source')
        import itertools
        for t in tables:
            cols=len(dst.execute('pragma table_info('+t+')').fetchall())
            q='select * from '+t+' order by '+','.join(map(str,range(1,cols+1)))
            require(all(a==b for a,b in itertools.zip_longest(src.execute(q),dst.execute(q),fillvalue=object())), 'frozen table changed '+t)
        n=dst.execute('select count(*) from binding').fetchone()[0]
        m=dst.execute('select count(*) from model').fetchone()[0]
        require((n,m)==(6495,3111), 'checkpoint projection totals drift')
        dst.close()
        receipt={'kind':'locked_scope_to_model_projection','bindings':n,'models':m,'packets':counts,'sha256':sha(target),'global_certified':0,
                 'rank_cache_current':False,'original_byte_reproduction':False,'missing_payload':'274 serialized scope projections do not contain the original full proof events'}
        (temp/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
        os.rename(temp,out)
        print(canon(receipt))

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('base','owner','out'):
        a.add_argument('--'+key,type=Path,required=True)
    main(**vars(a.parse_args()))
