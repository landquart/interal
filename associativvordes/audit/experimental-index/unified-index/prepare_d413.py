"""Export deterministic sense-level inputs without requesting or inventing ratings."""
from pathlib import Path
import collections,sqlite3,json,hashlib,sys

def dumps(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))

def gloss_for(mid,lid,sid,language,p,archive,intake):
    if p.get('gloss'): return 'membership.gloss',p['gloss']
    if archive: return 'et11.exact_membership_sense',archive
    if intake:
        assert (intake['lexeme_id'],intake['sense_id'],intake['language'])==(lid,sid,language)
        loci=intake.get('source_loci',[])
        packet=((p.get('source') or {}).get('published_binding') or {})
        if packet.get('source_reading') and (packet.get('id'),packet.get('sense_id'),packet.get('lexeme_id'))==(mid,sid,lid) and packet.get('source_locus') in loci:
            return 'published_binding.source_reading',packet['source_reading']
        proof=p.get('proof') or {}
        loc=proof.get('exact_authorized_scope_locus')
        if loc and loc in loci and loc[0]==language and proof.get('lemma')==intake['word']:
            slot=(proof.get('sense_slots') or {}).get(str(loc[4]))
            if slot: return 'proof.exact_authorized_scope_locus',slot
        doc=(p.get('exact_documentary_record') or {}).get('source') or {}
        if doc.get('glosses') and [language,doc.get('archive_sha256'),doc.get('line'),doc.get('raw_sha256'),doc.get('slot')] in loci:
            return 'exact_documentary_record.source',doc['glosses']
    owner=p.get('owner_decision') or {}
    if p.get('authority')=='owner_confirmed_exact_model_review' and owner.get('gloss') and p.get('sense')==sid and p.get('lexeme')==lid:
        return 'owner_decision.gloss',owner['gloss']
    return 'unresolved',None

def unpack(q):
    import base64,gzip
    blob=Path(__file__).with_name("v26.b64").read_bytes()
    raw=gzip.decompress(base64.b64decode(blob,validate=True))
    assert hashlib.sha256(raw).hexdigest()=="08ea31d2f71ebaba456fbe24b456a57a3573f54f1785c32a99d866ecafa28f31"
    expected,rows=json.loads(raw)
    fields=['id','lexeme_id','sense_id','family','language','word','source_loci','decision_id']
    identity=[json.loads(p) for p, in q('select payload from intake_identity order by id')]
    assert len(rows)==len(identity)==2133
    assert sorted(x[0] for x in rows)==list(range(1,2134))
    assert hashlib.sha256(dumps([[x.get(k) for k in fields] for x in identity]).encode()).hexdigest()==expected
    return {x['id']:v for x,v in zip(identity,rows,strict=True)}

def main(db,out):
    out.mkdir()
    q=sqlite3.connect(db.resolve().as_uri()+'?mode=ro&immutable=1',uri=True).execute
    assert q('select count(*) from d411_history').fetchone()==(13240,)
    assert q('select count(*) from ipm_lexeme_source where ipm_upper is null').fetchone()==(116,)
    counts=collections.Counter()
    recovered=unpack(q)
    assert hashlib.sha256(Path(__file__).with_name('readings.json').read_bytes()).hexdigest()=='08bee4fcabab624285f527ec3031522126f9f98c07dc80c3f5a7d35cb48d8527'
    articles={r['id']:r for r in json.loads(Path(__file__).with_name('readings.json').read_text())}
    seen=set()
    with (out/'scopes.jsonl').open('w') as f:
        for i,l,s,fam,lang,p,m,h,a,w,form,target,lo,hi,keep in q("""
        select b.membership_id,m.lexeme_id,m.sense_id,m.family,m.language,m.payload,k.model,
               h.gloss,a.payload,k.word,t.form,t.target,k.F_min,k.F_max,k.possible
        from binding b join membership m on b.membership_id=m.id
        left join stage643_v313_development_model_identity_alias alias on alias.alias_model_id=b.model_id
        join d411_candidate k on k.model=coalesce(alias.canonical_model_id,b.model_id) and m.lexeme_id=k.lexeme and k.projection='stage643_model_rank'
        left join d411_family t on t.id=m.family
        left join d411_history h on h.id=m.id and h.family=m.family and h.lexeme=m.lexeme_id
          and h.sense=m.sense_id and h.language=m.language and h.disposition='linked'
        left join intake_identity a on a.id=m.id order by m.id"""):
            assert i not in seen
            seen.add(i)
            source,gloss=gloss_for(i,l,s,lang,json.loads(p),h,json.loads(a) if a else None)
            packet=json.loads(p)
            prior=recovered.get(i)
            if not gloss and prior:
                assert a and json.loads(a)['family']==fam
                source,gloss='stage642-v26',prior[1]
            if not gloss and packet['authority']=='owner_confirmed_exact_model_review':
                own=packet['original_owner_membership']
                raw=own['source_reading']
                assert own['sense_id']==s and raw['word']==w and raw['language']==lang
                source,gloss='original_owner_membership.source_reading',raw['gloss']
            # A slot number alone is never a definition.
            if isinstance(gloss,dict):
                gloss=None
                proof=packet.get('proof') or {}
                intake=json.loads(a)
                loci=intake['source_loci']
                assert len(loci)==1
                loc=loci[0]
                if proof.get('pinned_intake_loci')==loci and proof.get('raw_sha256')==loc[3] and proof.get('source_edition_sha256')==loc[1]:
                    source,gloss='pinned_intake_loci',proof['sense_slots'][str(loc[4])]
                else:
                    source='slot_only'
                    extra=articles.get(i)
                    if extra:
                        assert (extra['source'],extra['word'])==(loc,w)
                        if extra['status']=='exact_row':
                            source,gloss='kaikki_exact',extra['gloss']
            if isinstance(gloss,list) and len(gloss)==1: gloss=gloss[0]
            if gloss: assert isinstance(gloss,(str,list))
            if not target:
                assert fam in ('stage64:owner-family:don','stage64:owner-family:just','stage64:owner-family:cit')
                form=fam.split(':')[-1]
            state='bounded_out' if not keep else 'missing_target' if not target else 'missing_gloss' if not gloss else 'needs_primary_and_evidence_check'
            supplement=articles.get(i)
            if supplement:
                assert gloss is None and supplement['status']=='different_edition'
                assert len(supplement['supplemental_readings'])==1 and supplement['supplemental_readings'][0]
                state='supplement_only'
            counts[state]+=1
            r=dict(id=i,model=m,lexeme=l,sense=s,family=fam,language=lang,word=w,gloss=gloss,gloss_source=source,v26_line=prior[0] if prior else None,v26_variant=prior[1] if prior and prior[1]!=gloss else None,
                   target=target,form=form,owner_hint={'stage64:owner-family:don':'дарить','stage64:owner-family:just':'справедливый'}.get(fam),
                   supplemental=supplement,F=[lo,hi],status=state,nominal_A=None,nominal_Pe=None,
                   A=[0,100],Pe=[0,hi],automatic_acceptance=False,primary_status='unchecked',
                   swow='pending' if lang in ('en','de','es') else 'no_local_source')
            r['input_sha256']=hashlib.sha256(dumps(r).encode()).hexdigest()
            print(dumps(r),file=f)
    assert len(seen)==8188
    with (out/'family-coverage.jsonl').open('w') as f:
        for fid,form,target,arch in q('select * from d411_family order by id'):
            for lang in ('de','en','es','fr','it','ru'):
                totals=dict(q('select disposition,count(*) from d411_history where family=? and language=? group by disposition',(fid,lang)))
                print(dumps(dict(family=fid,language=lang,form=form,target=target,archive_only=bool(arch),history=totals,
                     primary_status='unchecked',active=q('select count(*) from membership m join binding b on m.id=b.membership_id where family=? and language=?',(fid,lang)).fetchone()[0])),file=f)
    assert counts==dict(bounded_out=108,needs_primary_and_evidence_check=8008,missing_target=6,supplement_only=66)
    print(dumps(counts))

def integrate(db,output,rows):
    import shutil,os
    temp=output.with_suffix('.partial')
    assert not temp.exists() and not output.exists()
    shutil.copyfile(db,temp)
    try:
        conn=sqlite3.connect(temp)
        with conn:
            conn.execute('begin immediate')
            conn.execute('create table d413_sense_input(id text primary key,model text,lexeme text,sense text,status text,payload text check(json_valid(payload)))')
            conn.execute('create table d413_family_language(family text,language text,payload text check(json_valid(payload)),primary key(family,language))')
            for line in (rows/'scopes.jsonl').open():
                r=json.loads(line)
                expected=r.pop('input_sha256')
                assert hashlib.sha256(dumps(r).encode()).hexdigest()==expected
                conn.execute('insert into d413_sense_input values(?,?,?,?,?,?)',(r['id'],r['model'],r['lexeme'],r['sense'],r['status'],line.strip()))
            for line in (rows/'family-coverage.jsonl').open():
                r=json.loads(line)
                conn.execute('insert into d413_family_language values(?,?,?)',(r['family'],r['language'],line.strip()))
            assert conn.execute('select count(*) from d413_family_language').fetchone()==(840,)
            assert conn.execute('''select count(*) from d413_sense_input d join membership m using(id)
               join binding b on m.id=b.membership_id
               left join stage643_v313_development_model_identity_alias a on a.alias_model_id=b.model_id
               where coalesce(a.canonical_model_id,b.model_id)=d.model and d.lexeme=m.lexeme_id and d.sense=m.sense_id''').fetchone()==(8188,)
            assert conn.execute('select count(*),sum(ipm_upper is null) from ipm_lexeme_source').fetchone()==(56650,116)
            assert not conn.execute('pragma foreign_key_check').fetchall()
            assert conn.execute('pragma integrity_check').fetchall()==[('ok',)]
        conn.close()
        os.replace(temp,output)
    finally:
        temp.unlink(missing_ok=True)

if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:3])
    main(source,dest)
    if len(sys.argv)>3: integrate(source,Path(sys.argv[3]),dest)
