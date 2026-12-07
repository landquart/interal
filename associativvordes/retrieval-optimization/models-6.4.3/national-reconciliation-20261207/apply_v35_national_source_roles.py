#!/usr/bin/env python3
"""Replay source-slot-only morphology; case-sensitive scoped models and original bytes."""
import argparse,base64,json,os,shutil,sqlite3,tarfile,tempfile
from collections import Counter
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,RANKS

BASE={'less':'bbd8952d47b9bdd17b9f0afcbeae356c9d1d94f008682135a1af574e67abb1ac',
      'cond':'c38eb1e3124619d10b6ee109aef7609fbd672db4e62a175baa35002792ad5843'}
PROOFS={
 'en-lexical-scope-guards.jsonl':'848104fe4ad30b28e415104459231929cc20f3637251f2cbd321d3f5f372deb2',
 'en-independent-donor-roles.jsonl':'07cc94fba4027fe677a1a58d31c360a12a5737407acb9d2f2f9cc4644ce1ae5b',
 'en-independent-donor-supplement.jsonl':'76141977fbdc75af941adb1224fc1324e9d483d4b29cd1bb4dd1fbf2eb07053c',
 'de-exact-typed-source-roles.jsonl':'48f746682827aeaa6eca9edb3e3afd49cb29c7d0e98e0c9505de7ec01dcea359',
}
TABLE='stage643_v35_exact_donor_and_technical_native_readings'
GC='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'

def build(root,lane,out):
    h=root/'national'
    s=h/'v35-proof'
    p=h/'live-v34'/f'{lane}.sqlite'
    require(not out.exists() and digest(p)==BASE[lane],'output exists or baseline drift')
    for f,z in PROOFS.items():require(digest(s/f)==z,'unrecognized reviewed decision packet: '+f)
    raw=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(raw)==CACHES['en'] and digest(s/'gcide-0.54.tar.xz')==GC,'unrecognized physical source edition')
    en={x['line']:x for x in load(raw)}; checked_de={}; rows={};counts=Counter()
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db,tarfile.open(s/'gcide-0.54.tar.xz','r:xz') as tar:
        gcide={}
        def gc(z):
            memb=z['member']
            if memb not in gcide:gcide[memb]=tar.extractfile(memb).read()
            raw=gcide[memb]
            def item(off,pin):
                end=raw.find(b'<ent>',off+1)
                require(raw[off:off+5]==b'<ent>' and sha(raw[off:end if end!=-1 else len(raw)])==pin,'original independent entry bytes changed')
            item(z['offset'],z['raw_sha256'])
            if 'direct_head' in z:item(z['direct_head']['offset'],z['direct_head']['raw_sha256'])
        def rank(m,t,ph,ord,exact,rh=None):
            require(t in RANKS,'rank-table mixing')
            p0=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
            require(sha(p0.encode())==ph and json.loads(p0)['recorded_competitors'][ord]==exact,'exact scope is not in this rank table')
            if rh:require(sha(db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0].encode())==rh,'rank payload drift')
        def anchor(sc,s,m,ph,word,first):
            x=db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                            on b.membership_id=m.id where m.id=?''',(sc,)).fetchone()
            require(x and x[:2]==(s,m) and sha(x[2].encode())==ph
                    and (v:=json.loads(x[2]))['documented_first_component']==first and v['word']==word,
                    'existing morphological witness missing or wrong')
        def english(q):
            line=q['source_line'];z=en[line];b=base64.b64decode(z['raw_base64'],validate=True)
            require(sha(b)==z['raw_sha256']==q['source_row_sha256'],'original english bytes drift')
            a=json.loads(b);v=a['senses'][q['source_slot']]
            require((a['word'],a['pos'],a['lang_code'])==(q['word'],q['pos'],'en')
                    and v.get('id')==q.get('source_sense',q.get('dictionary_sense'))
                    and v['glosses']==q.get('source_glosses',q.get('dictionary_glosses'))
                    and not v.get('alt_of') and not v.get('form_of'),'exact English sense or autonomous head drift')
            return a,v
        def add(m,q,ref,sense,classification,proof_type,projection):
            require(ref==q['word']+'\t'+q['pos'],'typed comparator required')
            k=(m,ref,sense);lang=q.get('language','en');
            if k not in rows:
                rows[k]=dict(lane=lane,language=lang,word=q['word'],pos=q['pos'],model=m,reference=ref,
                    classification=classification,independent_proof_type=proof_type,projection_refs=[],
                    membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
                counts[lang]+=1
            r=rows[k]
            require(r['classification']==classification and r['independent_proof_type']==proof_type,'ambiguous accepted proof')
            r['projection_refs'].append(projection)
        for q in load(s/'en-lexical-scope-guards.jsonl'):
            if q['lane']!=lane:continue
            m,t=q['model'],q['rank_table']; ref=q['pool_record'][1]
            require(q['review_scope_only'] and not any(q[k] for k in ('whole_word_closure','frequency_changed','rank_mutation','normative_admission')),
                    'unintended whole-word or frequency claim')
            rank(m,t,q['pool_sha256'],q['pool_ordinal'],q['pool_record'])
            a,v=english(q)
            rawet=(a.get('etymology_text') or '').strip()
            literal=rawet.rsplit('\n',1)[-1] if rawet.startswith('Etymology tree\n') else rawet
            tm=[dict(name=z['name'],args=z.get('args',{})) for z in a.get('etymology_templates',[])]
            require(q['literal_formation']==literal and all(t in tm for t in q['templates']),
                    'literal etymology linkage drift '+q['word'])
            if w:=q['witness']:anchor(w['scope'],w['sense'],w['model'],w['membership_payload_sha256'],w['word'],w['first_component'])
            r=v.get('id') or 'en-line-slot:'+str(q['source_line'])+':'+str(q['source_slot'])
            add(m,q,ref,r,q['review_kind'],'audited_frozen_exact_dictionary_etymology',q)
        for ff in ('en-independent-donor-roles.jsonl','en-independent-donor-supplement.jsonl'):
            for q in load(s/ff):
                scope=[z for z in q['pool_scopes'] if z['lane']==lane]
                if not scope:continue
                l,=scope; m=q['target_model'];ref=q['reference']
                require(q['model']==m and q['no_frequency_admission_or_rank_change'] and q['not_exhaustive_over_lexeme'],
                        'inaccurate broad evidence transfer')
                rank(m,'stage643_model_rank',l['pool_sha256'],l['pool_ordinal'],l['row'])
                a,v=english(q)
                require(q['recipient_etymology']==a['etymology_text'].strip().rsplit('\n',1)[-1],'recipient origin drift')
                for sc,si,w,gl,f,ph in l['model_bound_witnesses']:anchor(sc,si,m,ph,w,f)
                gc(q['independent_gcide'])
                r=v.get('id') or 'en-line-slot:'+str(q['source_line'])+':'+str(q['source_slot'])
                require((m,ref,r) not in rows,'duplicate proof scope must be reconciled explicitly, not counted')
                add(m,q,ref,r,'independent_original:'+q['status'],'pinned_kaikki_and_original_gcide_scope',q|dict(pool_scopes=[l]))
        for q in load(s/'de-exact-typed-source-roles.jsonl'):
            if q['lane']!=lane:continue
            m,t,ref=q['model'],q['rank_table'],q['exact_typed_reference']
            require(q['status']=='exact_documentary_model_role_only'
                    and q['mutation_policy']=='no_admission_frequency_rank_mutation_or_untyped_reinterpretation','broader German admission prohibited')
            for k in q['pool_locks']:rank(m,t,q['pool_sha256'],k['source_rank_ordinal'],k['source_rank_record'],q['confirmed_current_rank_record_sha256'])
            for a in q['active_exact_first_formative_anchors']:
                anchor(a['scope'],a['sense'],m,a['membership_payload_sha256'],a['word'],a['first'])
            for a in q['sources']:
                fn=a['raw_sha256']+'.html'
                require(fn==a['raw_file'] and 'duden.de/rechtschreibung/' in a['url'],'unverified original source pointer')
                if fn not in checked_de:
                    f=s/'de-raw'/fn
                    require(digest(f)==a['raw_sha256'],'original German dictionary bytes changed')
                    from lxml import html
                    doc=html.parse(str(f))
                    norm=lambda e:' '.join(e.text_content().replace('\xad','').split())
                    head=doc.xpath('//main//h1')
                    require([e.get('href') for e in doc.xpath('//link[@rel="canonical"]')]==[a['url']] and
                            len(head)==1 and head[0].sourceline==a['head_line'] and norm(head[0]).split(', ')[0]==a['head'],
                            'original German exact head locator changed '+a['head'])
                    senses=doc.xpath('//*[@id="bedeutungen" or @id="bedeutung"]//*[starts-with(@id,"Bedeutung-")] | //*[@id="bedeutungen" or @id="bedeutung"]//div[contains(@class,"division__text")]')
                    if not senses:senses=doc.xpath('//*[@id="bedeutungen" or @id="bedeutung"]')
                    checked_de[fn]=[(e.sourceline,norm(e).split(' 💡')[0]) for e in senses]
                require((a['definition_line'],a['definition']) in checked_de[fn],'German definition locator/text changed')
            d=q['sources'][0]
            require(d['head']==q['word'],'exact target head misidentified')
            add(m,q,ref,'de-duden:'+d['raw_sha256']+':'+str(d['definition_line']),q['status'],'exact_live_base_and_pinned_duden_definition',q)
    require(rows and all(len(r['projection_refs']) in (1,2) for r in rows.values()),'no evidence or rank table repetitions')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(rows),by_language=dict(counts),
                exact_projections=sum(len(v['projection_refs']) for v in rows.values()),global_certifications=0,
                rank_frequency_membership_change=False)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();build(a.root,a.lane,a.out)
