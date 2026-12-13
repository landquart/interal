"""Reconcile D416 against pinned structural identities and explicit decisions."""
import sqlite3,sys,hashlib,shutil,tempfile,base64,gzip,json
from pathlib import Path
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def run(previous,source,ledger,dest):
    if not __debug__:raise RuntimeError('Assertions required')
    assert digest(previous)=='2040d22f4f3165d6e41f29880e982277960dee2aa93ba9fe7a997f40c86cd017'
    assert digest(source)=='ca1942ea31f7d1bf9e93378b085bff0f423983b4bac06d76e64ecb0863745a39'
    rows=gzip.decompress(base64.b64decode(ledger.read_bytes()))
    assert hashlib.sha256(rows).hexdigest()=='f2c86b6c3e8b38e5d1327b1681bec7e8daf65b3f0f4fed434f491a91cb9aa1ac'
    if dest and dest.exists():raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent if dest else None) as temp:
        p=Path(temp)/'index.db'
        shutil.copyfile(previous,p)
        db=sqlite3.connect(p,uri=True)
        q=db.execute
        q('attach ? as src',(source.resolve().as_uri()+'?mode=ro&immutable=1',))
        db.executescript("""
        pragma foreign_keys=on;
        begin;
        create table owner_link(owner_id text primary key, target_id text unique not null,
          link_type text not null, archive_id text, decision_id text, correspondence text, reading text);
        create table unbound(id text primary key, family text references family, language text,
          word text, lexeme text, sense text, gloss text, reason text,
          foreign key(id) references owner_link(owner_id));
        create table alternative(id text references unbound, model text, component text,
          primary key(id,model));
        create table intake(id text primary key, family text references family, language text, word text,
          pos text, lexeme text, sense text, head text, decision_id text, evidence_ids text,
          source_loci text, active integer);
        insert into intake select i.id,json_extract(i.payload,'$.family'),json_extract(i.payload,'$.language'),
          json_extract(i.payload,'$.word'),json_extract(i.payload,'$.pos'),json_extract(i.payload,'$.lexeme_id'),
          json_extract(i.payload,'$.sense_id'),json_extract(i.payload,'$.lexical_head_id'),
          json_extract(i.payload,'$.decision_id'),json_extract(i.payload,'$.evidence_ids'),
          json_extract(i.payload,'$.source_loci'),e.id is not null
          from src.intake_identity i left join entry e on i.id=e.id order by i.id;
        create table lineage(id text primary key references history(id), state text, queue text, residual text,
          successor text, direct_review text, later_review text);
        drop view catalogue;
        create view catalogue as
          select m.family,m.language,e.model,e.word,e.lexeme,e.sense,e.id,e.gloss,'binding' kind
          from entry e join model m on e.model=m.id
          union all select family,language,null,word,lexeme,sense,id,gloss,'archive_base' from bases
          union all select family,language,null,word,lexeme,sense,id,gloss,'owner_unbound' from unbound;
        create view coverage as select fl.*,
          (select count(*) from unbound u where u.family=fl.family and u.language=fl.language) unbound_count
          from family_language fl;
        create view provenance as select c.*,h.source_row,h.word as archived_label,
          i.head,i.pos as intake_pos,i.decision_id as intake_decision,i.evidence_ids,i.source_loci,
          o.owner_id,o.link_type,o.decision_id as owner_decision,o.correspondence,o.reading
          from catalogue c left join owner_link o on o.target_id=c.id
          left join history h on h.id=coalesce(o.archive_id,c.id) and h.lexeme=c.lexeme and h.sense=c.sense
          left join intake i on i.id=c.id and i.lexeme=c.lexeme and i.sense=c.sense;
        create view transfers as select h.id original_id,h.family original_family,
          c.id current_id,c.family current_family,c.word,c.language from history h
          join lineage l on h.id=l.id join catalogue c on l.successor=c.id where h.family<>c.family;
        create view missing_reading as select id,language,word,lexeme,sense,source_loci
          from provenance where gloss is null;
        """)
        for a in map(json.loads,rows.splitlines()):
            i=a['id']
            assert q("select lexeme,sense,family,language,word,role from history where id=? and disposition='archive_unlinked'",(i,)).fetchone()==tuple(a[k] for k in ('lexeme','sense','family','language','word','role'))
            targets=a['owner_successors']
            assert len(targets)<=1
            if targets:
                assert q("select lexeme,sense,json_extract(m.payload,'$.archive_membership_id') from entry e join src.membership m on m.id=e.id where e.id=?",targets).fetchone()==(a['lexeme'],a['sense'],i)
            q("""insert into lineage values(?,?,?,?,?,
              (select status from src.direct_model_review where scope=?),
              (select json_extract(payload,'$.status') from src.stage643_national_residual_reconciliation where id=?))""",
              (i,a['state'],a['queue'],a['residual'],targets[0] if targets else None,i,i))
        for oid,status,bound,raw in q('select * from src.owner_model_resolution order by scope'):
            v=json.loads(raw)
            o=v['original_owner_membership']
            identity=(v['family'],v['language'],v['word'],v['lexeme'],v['sense'])
            assert (o['scope'],o['lexeme_id'],o['sense_id'],o['authority'])==(v['family'],v['lexeme'],v['sense'],'owner_explicit')
            assert oid==v['scope'] and o['owner_decision']==v['owner_decision_id']
            q('insert into owner_link values(?,?,?,?,?,?,?)',(oid,bound or oid,status,v['archive_membership_id'],v['owner_decision_id'],o.get('approved_correspondence'),dump(o['source_reading'])))
            if bound:
                assert status in ('documented','existing_binding_alias')
                assert q("select family,language,word,lexeme,sense from catalogue where id=? and kind='binding'",(bound,)).fetchone()==identity
                continue
            assert status=='reviewed_source_disagreement' and not v['first_component_proven']
            gloss=v['owner_decision']['gloss']
            assert q('select family,language,word,lexeme,sense,gloss from history where id=?',(v['archive_membership_id'],)).fetchone()==identity+(gloss,)
            assert not q("select 1 from catalogue where family=? and lexeme=? and sense=?",(v['family'],v['lexeme'],v['sense'])).fetchone()
            q('insert into unbound values(?,?,?,?,?,?,?,?)',(oid,*identity,gloss,status))
            for alt in v['alternative_models']:
                q('insert into alternative values(?,?,?)',(oid,alt['model'],alt['component']))
        # These 49 source keys have only a lexeme locator. Do not assign new decisions or migrate senses.
        q("""insert into owner_link select i.id,e.id,'prior_owner_lexeme_locator',h.id,null,null,null
          from src.ipm_scope i join entry e on e.lexeme=i.lexeme_id
          join history h on h.id=e.id and h.lexeme=e.lexeme and h.sense=e.sense
          join src.membership m on m.id=e.id and m.family=h.family and m.language=h.language
          where i.kind='owner' and json_extract(m.payload,'$.authority')='prior_owner_working_scope'
          and i.id not in(select owner_id from owner_link) order by i.id""")
        assert not q("select id from src.ipm_scope where kind='owner' except select owner_id from owner_link").fetchall()
        assert not q('select id from catalogue intersect select id from suspended').fetchall()
        assert not q('select id from provenance where source_row is null and owner_id is null and intake_decision is null').fetchall()
        assert not q("""select id,family,language,lexeme,sense,word from intake where active
          except select id,family,language,lexeme,sense,word from catalogue where kind='binding'""").fetchall()
        assert not q("select id from missing_reading where coalesce(json_array_length(source_loci),0)=0").fetchall()
        assert q('select count(*) from intake where not active').fetchone()==(64,)
        assert q('select count(successor) from lineage').fetchone()==(33,)
        assert q("select count(distinct id) from provenance").fetchone()==(8584,)
        expected=dict(catalogue=8584,entry=8188,model=4007,owner_link=88,alternative=2,
          unbound=1,transfers=4,provenance=8584,lineage=568,intake=2133,missing_reading=66)
        for t,n in expected.items():assert q('select count(*) from '+t).fetchone()==(n,),t
        db.commit()
        q('detach src')
        assert q('pragma integrity_check').fetchall()==[('ok',)] and not q('pragma foreign_key_check').fetchall()
        db.close()
        print(dump(dict(counts=expected,sha256=digest(p))))
        if dest:p.rename(dest)
if __name__=='__main__':run(*map(Path,sys.argv[1:4]),None if sys.argv[4]=='--dry-run' else Path(sys.argv[4]))
