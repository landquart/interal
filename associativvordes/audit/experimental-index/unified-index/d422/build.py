"""Reattach the original development records. No new lexical identities are issued."""
from pathlib import Path
import argparse, hashlib, json, os, shutil, sqlite3, tarfile, tempfile

ROOT=Path(__file__).resolve().parent
PARENT='c60b220e30e511a44bacce71c9f7377f3222a7224c29056226e38e0c53bab0b7'
REFERENCE='59929a0b7f5fe378d501fe8ec77909bea5b95040a0c0a5128f1c71e46231aecb'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def ro(path):
    return path.resolve().as_uri()+'?mode=ro&immutable=1'


def dump(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))


def recover(c,archive):
    q=c.execute
    families={i for i, in q("select id from family where origin='development'")}
    hist={r[0]:r[1:] for r in q('select id,lexeme,sense,family,language,word,source_row from history')}
    lexemes={x[0] for x in hist.values()}
    assert len(lexemes)==len(hist)==7651
    tables={k:{} for k in ('lexemes','memberships','correspondences','evidence','decisions','senses')}
    with tarfile.open(archive,'r|xz') as t:
        for member in t:
            name=Path(member.name).stem
            if name not in tables or member.name!='database/'+name+'.jsonl' or not member.isfile():
                continue
            table=tables[name]
            for line in t.extractfile(member):
                r=json.loads(line)
                if name in ('lexemes','memberships'):
                    key=r['id']
                    if key not in (lexemes if name=='lexemes' else hist):
                        continue
                elif name in ('correspondences','senses'):
                    if r['lexeme_id'] not in lexemes:
                        continue
                    key=r['id']
                else:
                    if r['membership_id'] not in hist:
                        continue
                    key=r['id'] if name=='evidence' else r['membership_id']
                assert key not in table
                table[key]=r
    assert set(tables['memberships'])==set(hist)==set(tables['decisions'])
    for mid,(lex,sense,f,lang,word,n) in sorted(hist.items()):
        m=tables['memberships'][mid]
        l=tables['lexemes'][lex]
        s=tables['senses'][sense]
        d=tables['decisions'][mid]
        assert (m['lexeme_id'],m['sense_id'],m['family_id'])==(lex,sense,f)
        assert s['lexeme_id']==lex and l['language']==lang
        assert f in families or (f is None and (m['family_label_id'] in families or
                    m['family_label_id'].startswith('et11:archive-family:')))
        assert m['locator']['row']==n and l['locator']==m['locator']==d['locator']
        assert l['canonical_id'] is None and l['lemma_id'] is None
        corr=m['correspondence_id']
        form=state=None
        if corr:
            a=tables['correspondences'][corr]
            assert (a['lexeme_id'],a['sense_id'],a['family_label_id'])==(lex,sense,m['family_label_id'])
            form,state=a['form'],a['status']
        q('insert into et_record values('+','.join('?'*23)+')',(
          mid,l['original_spelling'],l['lemma_candidate'],l['canonical_id'],l['lemma_id'],l['identity_status'],
          dump(l['lookup_forms']),l['pos'],s['gloss'],s['status'],m['family_label_id'],m['model_id'],
          corr,form,state,d['id'],d['working_decision'],d['reason'],d['correction_status'],
          d['exclusion_class'],m['status'],m['source_status'],dump(m['locator'])))
        for j,eid in enumerate(m['evidence_ids']):
            e=tables['evidence'].pop(eid)
            assert e['membership_id']==mid and e['locator']==m['locator']
            if e['kind']=='documented_chain':
                q('insert into et_chain values(?,?,?,?,?,?)',(mid,j,eid,e['formal_chain'],e['semantic_chain'],e['verification']))
            else:
                assert e['kind']=='citation_assertion'
                q('insert into et_citation values(?,?,?,?,?,?,?)',(mid,j,eid,e['field'],e['raw_text'],dump(e['references']),e['verification']))
    assert not tables['evidence']


def check(c):
    q=c.execute
    assert q('pragma main.integrity_check').fetchall()==[('ok',)]
    assert not q('pragma main.foreign_key_check').fetchone()
    for name, in q("select name from parent.sqlite_master where type='table' union select 'catalogue' union select 'membership_register'"):
        for a,b in [('parent','main'),('main','parent')]:
            assert not q(f'select * from {a}.{name} except select * from {b}.{name}').fetchone(),name
        assert q('select count(*) from parent.'+name).fetchone()==q('select count(*) from main.'+name).fetchone()
    assert q('select count(*),count(correspondence_id),count(canonical_id),count(lemma_id) from et_record').fetchone()==(7651,7106,0,0)
    assert q('select count(*) from et_chain').fetchone()==(7651,)
    assert q('select count(*),sum(json_array_length(refs)) from et_citation').fetchone()==(21427,49333)
    assert q('select count(*),count(distinct id) from record_path').fetchone()==(8648,8648)
    assert not q('select id from record_path where active and archive_id is null and intake_decision is null and owner_decision is null').fetchone()
    assert q('select count(*) from record_path where archive_id is null and active and head is null').fetchone()==(1,)


def build(parent,archive,dest,dry):
    if not __debug__ or sha(parent)!=PARENT or sha(archive)!=REFERENCE:
        raise ValueError('input lock')
    if dest.exists():
        raise FileExistsError(dest)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path=Path(tmp)/'index.db'
        shutil.copyfile(parent,path)
        c=sqlite3.connect(path,uri=True)
        try:
            c.execute('pragma foreign_keys=on')
            c.execute('attach ? as parent',(ro(parent),))
            c.executescript((ROOT/'schema.sql').read_text(encoding='utf-8'))
            recover(c,archive)
            check(c)
            counts={t:c.execute('select count(*) from '+t).fetchone()[0] for t in
                'et_record et_chain et_citation et_reference record_path catalogue membership_register entry model family national'.split()}
            c.commit()
        finally:
            c.close()
        result=dict(counts=counts,parent=PARENT,sha256=sha(path),sqlite=sqlite3.sqlite_version,
                    reference=REFERENCE,schema=sha(ROOT/'schema.sql'))
        if not dry:
            os.link(path,dest)
        return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run',action='store_true')
    for k in ('parent','archive','dest'):
        p.add_argument(k,type=Path)
    args=p.parse_args()
    print(dump(build(args.parent,args.archive,args.dest,args.dry_run)))
