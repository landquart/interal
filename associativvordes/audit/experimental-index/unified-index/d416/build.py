"""D416. Structural data only, no ranking or external services."""
from pathlib import Path
import json,sqlite3,tempfile,sys,hashlib
from unpack import BASE,ROOT,checksum

def build(base,output):
    if not __debug__:raise RuntimeError('Assertions required')
    if checksum(base)!=BASE:raise ValueError('wrong source')
    if output and output.exists():raise FileExistsError(output)
    with tempfile.TemporaryDirectory(dir=output.parent if output else None) as tmp:
        path=Path(tmp)/'index.sqlite'
        db=sqlite3.connect(path,uri=True)
        q=db.execute
        q('attach ? as old',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
        db.executescript("""
        pragma foreign_keys=on;
        begin;
        create table family(id text primary key, form text not null, target text, origin text);
        insert into family select id,form,target,'development' from old.d414_family order by id;
        insert into family select distinct m.family,json_extract(s.payload,'$.form'),null,'owner'
          from old.membership m join old.d414_sense_input s on m.id=s.id
          where m.family not in (select id from old.d414_family) order by 1;
        create table model(id text primary key, family text references family, language text not null);
        insert into model select id,family,language from old.model where id in
          (select model from old.d414_sense_input) order by id;
        create table model_alias(alias text primary key, canonical text references model);
        insert into model_alias select alias_model_id,canonical_model_id from old.stage643_v313_development_model_identity_alias order by 1;
        create table entry(id text primary key, model text not null references model,
          lexeme text not null, sense text not null, word text not null, gloss text, gloss_source text,
          original_model text not null, first_component text, chain text);
        insert into entry select s.id,s.model,s.lexeme,s.sense,l.word,json_extract(s.payload,'$.gloss'),
          json_extract(s.payload,'$.gloss_source'),b.model_id,json_extract(m.payload,'$.documented_first_component'),
          json_extract(m.payload,'$.reviewed_chain')
          from old.d414_sense_input s join old.membership m on s.id=m.id and m.lexeme_id=s.lexeme and m.sense_id=s.sense
          join old.binding b on b.membership_id=s.id left join model_alias a on b.model_id=a.alias
          join old.lexical_identity l on l.id=s.lexeme and l.language=m.language
          join model t on t.id=s.model and t.family=m.family and t.language=m.language
          where coalesce(a.canonical,b.model_id)=s.model and l.word=json_extract(s.payload,'$.word') order by s.id;
        create index entry_by_model on entry(model,word,lexeme,sense,id);
        create index entry_by_word on entry(word,model);
        create index entry_by_sense on entry(sense,lexeme);
        create view model_word as select model,word,count(distinct lexeme) as lexemes,
          count(distinct sense) as senses,count(*) as bindings from entry group by model,word;
        create view model_lexeme as select model,lexeme,word,count(*) as bindings from entry group by model,lexeme,word;
        create table history as select * from old.d414_history order by id;
        create unique index history_id on history(id);
        create view bases as select * from history where role='base';
        create table suspended as select id,family,language,lexeme_id,sense_id from old.membership
          where id not in (select id from entry) order by id;
        create table national as select * from old.d414_scope order by census_id,slot;
        create unique index national_id on national(census_id,slot);
        create table review(census_id text,slot integer,record_id integer,sense_index integer,
          missing text,section integer,reason text,primary key(census_id,slot),
          foreign key(census_id,slot) references national(census_id,slot));
        create view nonadmitted as select n.*,r.missing,r.section,r.reason from review r
          join national n using(census_id,slot);
        create view family_language as
          with lang(l) as (values('en'),('de'),('fr'),('es'),('it'),('ru')),
          counts as (select family,language,count(distinct model) models,count(*) bindings
          from entry e join model t on t.id=e.model group by family,language),
          b as (select family,language,count(*) bases from bases group by family,language)
          select f.id family,l language,coalesce(models,0) models,coalesce(bindings,0) bindings,coalesce(bases,0) bases
          from family f cross join lang left join counts c on c.family=f.id and c.language=l
          left join b on b.family=f.id and b.language=l;
        create view catalogue as
          select m.family,m.language,e.model,e.word,e.lexeme,e.sense,e.id,e.gloss,'binding' kind
          from entry e join model m on e.model=m.id
          union all select family,language,null,word,lexeme,sense,id,gloss,'archive_base' from bases;
        """)
        for line in (ROOT/'review.tsv').read_text().splitlines():
            key,n,k,why,section,reason=line.split('\t')
            matches=q("""select slot from national where census_id=? and status='undecided'
              and json_extract(source,'$[1]')=? and json_extract(source,'$[2]')=?""",(key,int(n),int(k))).fetchall()
            assert len(matches)==1
            q('insert into review values(?,?,?,?,?,?,?)',(key,matches[0][0],int(n),int(k),why,int(section),reason))
        assert not q("select census_id,slot from national where status='undecided' except select census_id,slot from review").fetchall()
        assert not q('select id from old.membership except select id from entry except select id from suspended').fetchall()
        assert not q('select id,model,lexeme,sense from old.d414_sense_input except select id,model,lexeme,sense from entry').fetchall()
        assert not q('select * from old.d414_history except select * from history').fetchall()
        assert not q('select * from old.d414_scope except select * from national').fetchall()
        assert not q('select id from bases intersect select id from entry').fetchall()
        expected=dict(family=115,model=4007,entry=8188,history=7651,bases=395,suspended=12,
          national=5831,nonadmitted=21,model_word=7734,model_lexeme=7784,family_language=690,catalogue=8583)
        for t,n in expected.items():
            actual=q('select count(*) from '+t).fetchone()[0]
            assert actual==n,(t,n,actual)
        assert q('select sum(bindings),sum(bases),sum(models) from family_language').fetchone()==(8188,395,4007)
        assert q('select count(distinct id) from catalogue').fetchone()==(8583,)
        assert q('select count(*) from entry where gloss is null').fetchone()==(66,)
        assert q('select count(*) from entry where original_model<>model').fetchone()==(1,)
        db.commit()
        q('detach old')
        assert q('pragma integrity_check').fetchall()==[('ok',)]
        assert not q('pragma foreign_key_check').fetchall()
        logical=hashlib.sha256()
        for row in db.iterdump():logical.update((row+'\n').encode())
        db.close()
        print(json.dumps(dict(counts=expected,source=BASE,logical=logical.hexdigest(),sqlite=checksum(path)),sort_keys=True))
        if output:path.rename(output)
if __name__=='__main__':
    build(Path(sys.argv[1]),None if sys.argv[2]=='--dry-run' else Path(sys.argv[2]))
