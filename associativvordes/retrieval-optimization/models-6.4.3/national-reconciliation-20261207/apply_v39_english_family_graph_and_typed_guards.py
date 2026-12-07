#!/usr/bin/env python3
"""Replay reviewed exact native English cohorts, two typed deformations and a protected source."""
import argparse,base64,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from collections import Counter
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,RANKS,ARCH

BASE={'less':'5148e98d308da11cbc26a5a22aad26dae7b5ac694cb9480221c98720009cd4e7',
      'cond':'4045c5608bb15e92113aeac942b6883f530556824d2f7cec1757b8808c0f444c'}
T='stage643_v39_exact_english_family_graph_readings'
G='stage643_v39_verified_exact_typed_root_guards'
P='stage643_v39_protected_existent_original_evidence'
FILES={
'en-v39-exact-rectificate-back-formation.jsonl':'ff0ad672176bab352f3fc2d5c1ac668c7d510a8e77382dcf40f84cd62a41a330',
'en-v39-fac-merc-two-typed-root-clipping-rank-audit.jsonl':'d28326ec9bf32ba159828ef2f9eb437fca1cd149b2ff5cc7774b0f506b056192',
'en-v39-fac-pon-shared-exact-native-roles.jsonl':'dda38c2b82379315c801445f9bdefda50fe2683efdf5d09402171e405e1f0311',
'en-v39-selected-frozen-raw.jsonl.gz':'6e690d51ccc1fbcf2afae787e687a532f8f40197c9b01393423483d8fde6b48c',
'en-v39-selected-source-locks.jsonl':'0bfcf194148d41ca73bb8f3eeea80d244bfc417bb93bcc9a7fc51e92f8caae97',
'nonexistent-ned-original-proof.json':'92c10551714bb9a9b622ec868e4e240acd109e3b28d7a87dc61ee4be3b2415db'}
OWNER_SHA='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'

def build(root,prev,owner,lane,out):
    h=root/'national'; s=h/'v39-proof'; p=prev
    require(not out.exists() and digest(p)==BASE[lane] and digest(root/'et11.zip')==ARCH,'baseline drift')
    for f,q in FILES.items():require(digest(s/f)==q,'reviewed evidence drift '+f)
    enc=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(enc)==CACHES['en'] and digest(owner)==OWNER_SHA,'source edition drift')
    c={q['line']:q for q in load(enc)}
    for q in load(s/'en-v39-selected-frozen-raw.jsonl.gz'):
        z=c[q['line']];require(q['raw_sha256']==z['raw_sha256'] and q['raw_base64']==z['raw_base64'],'independent physical cache diverges')
    actualq=root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'
    qi={sha(canon(q).encode()):q for q in load(actualq) if q['language']=='en'}
    def read(w,p,i,fp):
        z=c[i];b=base64.b64decode(z['raw_base64'],validate=True)
        require(sha(b)==z['raw_sha256']==fp,'physical exact English row changed')
        a=json.loads(b);require((a['word'],a['pos'],a['lang_code'])==(w,p,'en'),'physical reading identity drift')
        return a
    def meaning(a,i,k,g):
        sl=a['senses'][i]
        require(sl.get('id')==k and sl['glosses']==g and not sl.get('alt_of') and not sl.get('form_of'),'exact lexical reading drift')
        return sl
    def lit(a):
        e=a.get('etymology_text','').strip()
        return e.rsplit('\n',1)[-1] if e.startswith('Etymology tree\n') else e
    with sqlite3.connect(owner.resolve().as_uri()+'?mode=ro',uri=True) as db:
        for t in ('owner_decision','catalog_decision'):
            for w in ('beneceptor','cm'):
                require(not db.execute('select 1 from '+t+' where instr(lower(payload),?) limit 1',('"'+w+'"',)).fetchone(),'owner overlap')
    rows={}; changes={}
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def rank(m,t,ph,o,exact,rh=None):
            require(t in RANKS,'rank-table scope mixing')
            p0=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
            rr=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
            p=json.loads(p0)
            require(sha(p0.encode())==ph and p['recorded_competitors'][o]==exact and (rh is None or rh==sha(rr.encode())),
                    'current model-specific comparison drift: '+m)
            return p,json.loads(rr)
        def witness(sc,si,m,ph,w,f):
            z=db.execute('select m.sense_id,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.id=?',(sc,)).fetchone()
            require(z and z[:2]==(si,m) and sha(z[2].encode())==ph and (j:=json.loads(z[2]))['word']==w and j['documented_first_component']==f,
                    'exact active first-formative witness drift '+str(sc))
        def add(m,q,r,v,kind):
            require(r==q['word']+'\t'+q['pos'],'typed comparator required')
            k=m,r,v
            require(k not in rows,'overlapping role requires exact reconciliation rather than double count')
            rows[k]=dict(lane=lane,language='en',word=q['word'],pos=q['pos'],classification=kind,projection_refs=[q],
                         membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
        for f in ('en-v39-fac-pon-shared-exact-native-roles.jsonl','en-v39-exact-rectificate-back-formation.jsonl'):
            for q in load(s/f):
                ls=[z for z in q['exact_competitor_links'] if z['projection']==lane]
                if not ls:continue
                l,=ls;m=q['target_model'];r=l['reference'];j=q['source']
                require(l['model']==m and q['family']=='et11:family:'+m.split(':')[2] and q['projection_application'].startswith('evidence-only;'),
                        'broader role than documented')
                rank(m,'stage643_model_rank',l['pool_sha256'],l['rank_ordinal'],l['row'])
                q0=qi[l['queue_origin_sha256']]
                require(q0['model']==m and q0['reference']==r and q0['kind']=='external','cohort source queue identity lost')
                a=read(q['word'],q['pos'],j['line'],j['raw_sha256'])
                v=meaning(a,j['slot'],q['dictionary_sense'],q['dictionary_glosses'])
                tp=[dict(name=z['name'],arguments=z.get('args',{})) for z in a.get('etymology_templates',[])]
                require(j['source_sha256']==c[j['line']]['source_sha256'] and lit(a)==q['national_edge']
                  and all(t in tp for t in q['published_template_local_analysis']),'documented structured analysis drift '+q['word'])
                w=q['base_attested_same_sense'][lane];witness(w['scope'],w['sense'],m,w['base_hash'],w['base_word'],w['first_component'])
                add(m,q|dict(base_attested_same_sense={lane:w},exact_competitor_links=[l]),r,v['id'],q['status'])
        for q in load(s/'en-v39-selected-source-locks.jsonl'):
            if q['lane']!=lane:continue
            m,t=q['model'],q['rank_table'];j=q['source'];r=q['rank_record'][1]
            require(q['no_mutations'] and len(j['s'])==1,'scoped proof flags')
            rank(m,t,q['pool_sha256'],q['ordinal'],q['rank_record'],q['rank_sha256'])
            a=read(q['word'],q['pos'],j['line'],j['raw_sha'])
            i,g,k=j['s'][0];v=meaning(a,i,k,g)
            require(j['source_sha']==c[j['line']]['source_sha256'] and j['ety'] in a.get('etymology_text','')
                  and all(t in a.get('etymology_templates',[]) for t in j['templates']),'explicit independent parsing no longer exact')
            if w:=q['antecedent']:witness(w['scope'],w['sense'],m,w['membership_payload_sha256'],w['word'],w['first_component'])
            add(m,q,r,v['id'],q['scope_proof_status'])
        for q in load(s/'en-v39-fac-merc-two-typed-root-clipping-rank-audit.jsonl'):
            w,m=q['word'],q['model']
            require(all(q[k] for k in ('forbid_global_certification','forbid_membership_or_frequency_mutation','forbid_mutating_bare_or_anonymous_or_other_POS')),
                    'guard may not change broad role')
            a=read(w,q['pos'],q['source_line'],q['source_row_sha256'])
            require(q['source_archive_sha256']==c[q['source_line']]['source_sha256'] and a['etymology_text']==q['source_etymology']
                    and [dict(slot=i,id=z['id'],glosses=z['glosses']) for i,z in enumerate(a['senses'])]==q['exact_source_readings']
                    and [dict(name=z['name'],args=z['args']) for z in a['etymology_templates']]==q['source_template_exact'],
                    'cannot infer entire POS inventory from partial source')
            if w=='beneceptor':require(len(a['senses'])==1 and 'bene(ficial)' in a['etymology_text'] and 'fic' not in w,'root loss not physically proven')
            else:require(w=='CM' and len(a['senses'])==12 and [i for i,z in enumerate(a['senses']) if 'commercial' in ' '.join(z['glosses'])]==[2]
                         and 'commercial + message' in a['etymology_text'] and 'merc' not in w.lower(),'other expanded initialism scope')
            require(not db.execute('select 1 from membership m join lexical_identity l on l.id=m.lexeme_id where l.word=? and m.family=?',
                         (w,'et11:family:'+m.split(':')[2])).fetchone(),'matching live membership may not be removed')
            for j in q['rank_records']:
                if j['lane']!=lane:continue
                t=j['rank_table'];rem=j['exact_rank_row']
                old=qi[j['exact_original_queue_row_sha256']]
                require(old['model']==m and old['reference']==rem[1] and any(x['word']==w for x in old['possible_origins'])
                  and rem[:2]==['external',w+'\tnoun'],'broader or ambiguous prior role')
                p0,r=rank(m,t,j['pool_sha256'],j['rank_ordinal'],rem,j['rank_payload_sha256'])
                arr=p0['recorded_competitors'];before=p0['unbounded_or_overlapping_recorded_competitors']
                require(arr.count(rem)==1 and r['open_external_competitors'].count(rem[1:3])==1
                       and not p0['global_certified'] and p0['strict_recorded_representative'] is None,'unplanned exception to existing rank')
                arr.remove(rem);r['open_external_competitors'].remove(rem[1:3])
                over=[z for z in before if z!=rem]
                require(len(arr)==j['remaining_current_pool_count'] and over,'rank may have moved or coverage changed')
                p0['unbounded_or_overlapping_recorded_competitors']=over
                changes[m,t]=(p0,r,q|dict(language='en',lane=lane,rank_table=t,exact_removed_comparison_rows=[rem],
                                         old_overlap_count=len(before),new_overlap_count=len(over)))
        past=json.loads((s/'nonexistent-ned-original-proof.json').read_bytes());i=past['scope']
        x=db.execute('select payload from stage643_v38_protected_original_historical_study where scope=?',(i,)).fetchone()[0]
        a=json.loads(x);final=(s/'source'/past['physical_original_excerpt'])
        require(past['sense']==a['sense'] and past['status']=='protected_historical_route_unmodified'
                 and sha(final.read_bytes())==past['excerpt_sha256'] and len(final.read_bytes())==
                   past['excerpt_inclusive_ocr_byte_range'][1]-past['excerpt_inclusive_ocr_byte_range'][0]+1,
                 'protected exact historical source linkage drift')
        past['previous_v38_protected_guard_sha256']=sha(x.encode())
        past['prior_model_hypotheses_retained']=a['prior_model_hypotheses_retained']
    require(len(changes)==4 and len(rows)==({'less':67,'cond':53}[lane]),'unexpected evidence scope census '+str(len(rows)))
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.execute('create table '+G+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
            db.execute('create table '+P+'(scope text primary key,payload text not null) without rowid')
            db.executemany('insert into '+T+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            for (m,t),(p0,r,q) in sorted(changes.items()):
                db.execute('update '+t+' set payload=? where model=?',(canon(r),m))
                db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(p0),t,m))
                db.execute('insert into '+G+' values(?,?,?)',(t,m,canon(q)))
            db.execute('insert into '+P+' values(?,?)',(i,canon(past)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(rows),
                proof_by_kind=dict(Counter(q['classification'] for q in rows.values())),exact_clipping_roles_removed=2,
                projected_rank_write_count=4,new_global_certifications=0,rank_winner_frequency_membership_change=False)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','prev','owner','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();build(a.root,a.prev,a.owner,a.lane,a.out)
