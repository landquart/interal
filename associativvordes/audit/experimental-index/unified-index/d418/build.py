"""Rebuild D418 from immutable D417 and D414. Python 3.11+."""
from pathlib import Path
import gzip, hashlib, json, os, shutil, sqlite3, sys, tempfile
from extract import ro, sha, dump, PARENT, STRUCTURE, GER_EXTRACT

ROOT = Path(__file__).resolve().parent
D414 = 'ca1942ea31f7d1bf9e93378b085bff0f423983b4bac06d76e64ecb0863745a39'
RU = '0b0a02c8533945965106f49f7d3e72a638278cfcd6fb0f67769d68703e7b993f'
EXPECTED = dict(archive_decision=76, archive_transfers=4, catalogue=8584, correction=11,
                decision=103, entry=8188, german_parallel=12, intake_outside_catalogue=64,
                intake_record=2133, model=4007, national_dictionary=5831, open_review=21,
                owner_link=88, proposed_models=26, reading_guide=66, reading_alias=15,
                transfers=5, witness=2225, witness_link=2257)


def locked(name, digest):
    raw = gzip.decompress((ROOT / name).read_bytes())
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(name)
    return json.loads(raw)


def decisions(c, data):
    c.executescript("""
    create table decision(id text primary key,owner_entry text,status text not null check(status in ('eligible','excluded')),
      family text references family,language text,word text,lexeme text,sense text,
      owner_id text unique references owner_link, archive_id text,correspondence text,reading text,
      decision_hash text,entry_hash text,membership_hash text,
      check((status='eligible')=(owner_id is not null)));
    create unique index decision_key on decision(family,language,lexeme,sense);
    create table prior_link as select * from owner_link order by owner_id;
    create table correction(target text primary key,status text,details text check(json_valid(details)),source_hash text);
    create table reading_alias(id text primary key,head text,word text,language text,family text references family,
      relation text,lemma text,archive_lexeme text,target_sense text,reading text,
      decision_id text,locus text,evidence_ids text,source_hash text);
    create table archive_decision(id text primary key references history(id),old_family text,
      family text references family,status text,reason text,source_hash text);
    create table intake_record(id text primary key references intake,decision_id text,status text,
      recorded_gloss text,membership_hash text,decision_hash text);
    create table witness(id text primary key,kind text,source_file text,file_hash text,
      source_row integer,row_hash text,record_hash text);
    create table witness_link(id text references intake,evidence_id text references witness,primary key(id,evidence_id));
    create table archive_note(id text primary key references entry,evidence_id text references witness,
      component text,reason text);
    """)
    for t, k in [('decision','decisions'),('correction','corrections'),('reading_alias','alias'),
                 ('archive_decision','archive'),('intake_record','intake'),('witness','evidence'),('archive_note','notes')]:
        rows = data[k]
        c.executemany('insert into '+t+' values('+','.join('?'*len(rows[0]))+')', rows)
    q = c.execute
    q('insert into witness_link select i.id,j.value from intake i,json_each(i.evidence_ids) j order by 1,2')
    assert q("""select count(*) from decision d join owner_link o on d.owner_id=o.owner_id
        join catalogue c on c.id=o.target_id and d.archive_id is o.archive_id
        where (d.family,d.language,d.word,d.lexeme,d.sense)=(c.family,c.language,c.word,c.lexeme,c.sense)
        and (o.decision_id is null or o.decision_id=d.id)""").fetchone()==(88,)
    assert not q("""select 1 from decision join catalogue using(family,language,lexeme,sense)
        where status='excluded'""").fetchone()
    c.executescript("""
    update owner_link as o set decision_id=d.id,correspondence=d.correspondence,reading=d.reading,
      link_type=case when o.link_type='prior_owner_lexeme_locator' then 'prior_owner_exact_decision'
      else o.link_type end from decision d where d.owner_id=o.owner_id;
    create view archive_transfers as select h.id original_id,h.family original_family,
      c.id current_id,c.family current_family,c.word,c.language from history h
      join lineage l on h.id=l.id join catalogue c on l.successor=c.id where h.family<>c.family;
    drop view transfers;
    create view transfers as select x.archive_id original_id,x.family original_family,
      o.target_id current_id,y.family current_family,y.word,y.language
      from decision x join decision y using(owner_entry,lexeme,sense,language,word)
      join owner_link o on o.owner_id=y.owner_id where x.status='excluded' and y.status='eligible' and x.family<>y.family;
    create view decision_path as select d.id decision_id,d.status,d.family,d.language,d.word,d.lexeme,d.sense,
      d.correspondence,o.target_id current_id,o.link_type,c.model,d.archive_id,d.reading from decision d
      left join owner_link o on d.owner_id=o.owner_id left join catalogue c on c.id=o.target_id;
    create view intake_outside_catalogue as select i.id,i.family,i.language,i.word,i.pos,i.sense,i.lexeme,
      r.status intake_status,r.recorded_gloss,i.decision_id,i.source_loci,i.evidence_ids
      from intake i join intake_record r using(id) where i.active=0;
    """)


def supplements(c, german):
    c.executescript("""
    create table supplement(id text primary key references entry,edition_status text check(edition_status='different_edition'),
      original_locus text,alternate_url text,response_hash text,alternate_gloss text,ru_translation text);
    create table german_parallel(id text primary key references supplement,word text,source_line integer,
      sense_slot integer,row_hash text,glosses text,archive_hash text);
    create view reading_guide as select m.*,a.evidence_id,a.component,a.reason,s.edition_status,s.alternate_url,
      s.response_hash,s.alternate_gloss,s.ru_translation,g.glosses parallel_glosses,g.source_line,g.sense_slot,
      g.row_hash,g.archive_hash from missing_reading m join supplement s using(id)
      join archive_note a using(id) left join german_parallel g using(id);
    """)
    q = c.execute
    raw = {i:json.loads(v)['supplemental'] for i,v in q(
        "select id,payload from src.d414_sense_input where status='supplement_only'")}
    ru = dict(s.split('\t') for s in (ROOT/'ru.tsv').read_text(encoding='utf8').splitlines())
    for i,w,loci in q('select id,word,source_loci from missing_reading order by id'):
        s = raw.pop(i)
        assert s['word']==w and s['id']==i and [s['source']]==json.loads(loci)
        q('insert into supplement values(?,?,?,?,?,?,?)',
          (i,s['status'],dump(s['source']),s['url'],s['response_sha256'],dump(s['supplemental_readings'][0]),ru.pop(w)))
    assert not raw and not ru
    for i,w,n,j,h,glosses in german['parallel']:
        assert q('select word from missing_reading where id=?',(i,)).fetchone()==(w,)
        q('insert into german_parallel values(?,?,?,?,?,?,?)',(i,w,n,j,h,dump(glosses),german['source']))


def national(c, german):
    c.executescript("""
    create table national_reading(census_id text,slot integer,word text,pos text,glosses text not null,
      editorial_gloss text,source_edition text,source_line integer,sense_offset integer,row_hash text,
      dictionary_id text,de_row_verified integer not null check(de_row_verified in (0,1)),
      primary key(census_id,slot),foreign key(census_id,slot) references national(census_id,slot));
    create index reading_word on national_reading(word,pos);
    create view national_dictionary as select n.family,n.language,r.word,r.pos,n.status,n.model,r.glosses,
      r.editorial_gloss,r.source_edition,r.source_line,r.sense_offset,r.row_hash,r.dictionary_id,
      r.de_row_verified,n.census_id,n.slot from national n join national_reading r using(census_id,slot);
    create view proposed_models as select n.model,n.family,n.language,count(*) as scope_count from national n
      left join model m on n.model=m.id where n.model is not null and m.id is null group by n.model,n.family,n.language;
    create view open_review as select d.*,r.missing,r.section,r.reason from national_dictionary d
      join review r using(census_id,slot);
    """)
    de = {(k,i):(n,j,h,g) for k,i,n,j,h,g in german['checked']}
    q = c.execute
    for k,i,lang,ref,src,status,m,orig,editorial,rm,base,rs in q("""
      select n.census_id,n.slot,n.language,n.reference,n.source,n.status,n.model,v.original_slot,
        v.reviewed_gloss,v.reviewed_scope_model,v.exact_whole_slot_model,v.reviewed_scope_status
      from national n join src.stage643_v406_reviewed_scope_formation v on n.census_id=v.census_id
        and n.slot=v.source_slot and n.reference=v.reference order by n.census_id,n.slot"""):
        a = json.loads(orig)
        assert a['source']==json.loads(src) and status==rs and m==(None if rs=='owner_excluded_reviewed_scope' else rm or base)
        ed,n,j,h,sid = a['source']
        assert a['glosses']
        w,pos = ref.split('\t')
        if lang=='de':
            assert ed==german['source'] and de.pop((k,i))==(n,j,h,a['glosses'])
        q('insert into national_reading values(?,?,?,?,?,?,?,?,?,?,?,?)',
          (k,i,w,pos,dump(a['glosses']),editorial,ed,n,j,h,sid,int(lang=='de')))
    assert not de


def check(c):
    q = c.execute
    for t, in q("select name from prior.sqlite_master where type='table' union select 'catalogue'"):
        target = 'prior_link' if t=='owner_link' else t
        a,b = 'select * from prior.'+t,'select * from main.'+target
        assert not q(a+' except '+b).fetchone() and not q(b+' except '+a).fetchone(), t
        assert q('select count(*) from prior.'+t).fetchone()==q('select count(*) from main.'+target).fetchone()
    assert not q('pragma main.foreign_key_check').fetchone()
    assert q('pragma main.integrity_check').fetchall()==[('ok',)]
    for t,n in EXPECTED.items():
        got = q('select count(*) from '+t).fetchone()[0]
        assert got==n,(t,n,got)


def build(parent, source, dest, dry=False):
    if not __debug__ or sha(parent)!=PARENT or sha(source)!=D414 or sha(ROOT/'ru.tsv')!=RU:
        raise ValueError('input lock or assertions disabled')
    data = locked('structural.json.gz', STRUCTURE)
    german = locked('german.json.gz', GER_EXTRACT)
    if dest.exists():
        raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path = Path(tmp)/'index.db'
        shutil.copyfile(parent, path)
        c = sqlite3.connect(path, uri=True)
        try:
            c.execute('pragma foreign_keys=on')
            c.execute('attach ? as src',(ro(source),))
            c.execute('attach ? as prior',(ro(parent),))
            decisions(c,data)
            supplements(c,german)
            national(c,german)
            check(c)
            c.commit()
        finally:
            c.close()
        receipt = dict(counts=EXPECTED,sha256=sha(path),sqlite=sqlite3.sqlite_version,parent=PARENT,
                       source=D414,ru=RU,structural=STRUCTURE,german=GER_EXTRACT)
        if not dry:
            os.link(path,dest)
        return receipt


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run',action='store_true')
    for name in ['parent','source','dest']:
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    print(dump(build(args.parent,args.source,args.dest,args.dry_run)))
