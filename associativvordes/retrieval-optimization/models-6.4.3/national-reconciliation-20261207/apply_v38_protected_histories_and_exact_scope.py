#!/usr/bin/env python3
"""Replay source-scoped additions without rewriting protected history, IPM or ranks."""
import argparse,base64,json,os,shutil,sqlite3,tempfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,RANKS,ARCH

BASE={'less':'82d09592a83a9ec5bbeab1f3231166df112d429dddb316e6a1be6bbdf6e98ef0',
      'cond':'d988afb969b1fe898056414e64fd73145a36c392e2cbd99c37249b06e9aaeeaf'}
FILES={'de-exact-perspective-compounds.jsonl':'c314771bcff61d8232137fc9275ae7584092b7170f079f50fefec17e806969d3',
       'en-distinct-plural-reading-guard.jsonl':'8386edc68273cbdc1a7b82b5f1ef08118c16fcea95cb9cf6e2bbb90584f524a0',
       'en-sensibility-physical-rows.jsonl.gz':'27e0cf2f41debb927f776e9f9035f711d8cfca54d532feeb338ea2b30ada9cd5',
       'protected-fin-primary-studies.jsonl':'b3818fdc4fa07474c2ef06149db5608e81415da9baa0d6d956be51cea2a2a98c',
       'protected-english-directional-studies.jsonl':'be0501172427d8f74881f0d25ad3142c77353fbfe39187bc40f04656c8829b36'}
T='stage643_v38_exact_variant_and_compound_scope'
P='stage643_v38_protected_original_historical_study'

def build(root,lane,out):
    h=root/'national'; s=h/'v38-proof'; p=h/'live-v37'/f'{lane}.sqlite'
    require(not out.exists() and digest(p)==BASE[lane] and digest(root/'et11.zip')==ARCH,'baseline drift')
    for f,q in FILES.items():require(digest(s/f)==q,'reviewed evidence drift '+f)
    raw={}
    for q in load(s/'en-sensibility-physical-rows.jsonl.gz'):
        b=base64.b64decode(q['b64'],validate=True);require(sha(b)==q['sha256'],'exact sense cache drift')
        raw[q['line']]=(q['sha256'],json.loads(b))
    docs={}; rows={}; archive={}
    def doc(n,h):
        require('/' not in n and '\\' not in n,'unscoped original locator')
        if (n,h) not in docs:
            b=(s/'source'/n).read_bytes();require(sha(b)==h,'original source changed '+n);docs[(n,h)]=b
        return docs[n,h]
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def rank(m,t,ph,o,exact,rh=None):
            require(t in RANKS,'rank-table scope mixing')
            p0=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
            rr=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
            require(sha(p0.encode())==ph and json.loads(p0)['recorded_competitors'][o]==exact and (rh is None or rh==sha(rr.encode())),
                    'current model-specific comparison drift: '+m)
        def witness(sc,si,m,ph,w,f):
            z=db.execute('select m.sense_id,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.id=?',(sc,)).fetchone()
            require(z and z[:2]==(si,m) and sha(z[2].encode())==ph and (j:=json.loads(z[2]))['word']==w and j['documented_first_component']==f,
                    'exact active first-formative witness drift '+str(sc))
        def add(m,q,r,v,kind,language):
            require(r==q['word']+'\t'+q['pos'],'typed comparator required')
            k=m,r,v
            if k not in rows:
                rows[k]=dict(lane=lane,language=language,word=q['word'],pos=q['pos'],classification=kind,projection_refs=[],
                             membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
            rows[k]['projection_refs'].append(q)
        for q in load(s/'de-exact-perspective-compounds.jsonl'):
            if q['lane']!=lane:continue
            m,t,ref=q['model'],q['rank_table'],q['exact_typed_reference']
            require(q['mutation_policy']=='no_admission_frequency_rank_mutation_or_untyped_reinterpretation','broader German role change')
            for j in q['pool_locks']:rank(m,t,q['pool_sha256'],j['source_rank_ordinal'],j['source_rank_record'],q['confirmed_current_rank_record_sha256'])
            for j in q['active_exact_first_formative_anchors']:witness(j['scope'],j['sense'],m,j['membership_payload_sha256'],j['word'],j['first'])
            j,b=q['sources'];physical=doc(j['raw_file'],j['raw_sha256'])
            require(j['extracted_sha256']==j['raw_sha256'] and j['matched_text'] in physical.decode().splitlines()[j['line']-1],
                    'exact optical specialist usage changed')
            body=doc(b['raw_file'],b['raw_sha256']).decode().splitlines()
            require('Bedeutung' in body[b['definition_line']-1] or 'division__text' in body[b['definition_line']-1],
                    'Duden base definition source changed')
            add(m,q,ref,'de-specialist:'+j['raw_sha256']+':'+str(j['line']),q['status'],'de')
        for q in load(s/'en-distinct-plural-reading-guard.jsonl'):
            if q['lane']!=lane:continue
            m=q['model'];require(q['rank_eligible_identity_unresolved'] and q['no_frequency_or_normative_mutation']
              and not q['exact_active_meaning_pinned'] and q['explicit_plural_parent_slots']==[0,9,10] and q['active_parent_slot']==1,'inflection guard broadened')
            rank(m,'stage643_model_rank',q['pool_sha256'],q['pool_ordinal'],q['pool_record'])
            fp,b=raw[q['source_line']];v=b['senses'][q['source_slot']]
            require(fp==q['source_row_sha256'] and (b['word'],b['pos'],v['id'],v['glosses'],v['form_of'])==
                    (q['word'],q['pos'],q['source_sense'],q['source_glosses'],q['relevant_structured_fields']['form_of']),
                    'literal grammatical number or parent reading drift')
            for x in q['relevant_pinned_parent_readings']:
                fp,b=raw[x['line']];sl=b['senses'][x['slot']]
                require(fp==x['source_row_sha256'] and b['word']==q['base'] and b['pos']==q['base_pos']
                  and sl['id']==x['source_sense'] and sl['glosses']==x['glosses'],'correct base sense not pinned')
                if x['slot']==q['active_parent_slot']:
                    z,=q['candidate_active_witnesses']
                    require(z['gloss'] in x['glosses'],'active sensory reading is evasively identified')
                    witness(z['scope'],z['sense'],m,z['membership_payload_sha256'],q['base'],z['first_component'])
            add(m,q,q['pool_record'][1],v['id'],'hold_exact_plural_reads_not_active_sensory_sense','en')
        for q in [*load(s/'protected-fin-primary-studies.jsonl'),*load(s/'protected-english-directional-studies.jsonl')]:
            ident=q['scope'];prior={}
            for tb,k in [('residual','id'),('direct_model_review','scope'),('stage643_national_residual_reconciliation','id')]:
                z=db.execute('select payload from '+tb+' where '+k+'=?',(ident,)).fetchone()[0]
                require(sha(z.encode())==q['protected_input_pins'][tb],'protected hypothesis or working decision changed')
                prior[tb]=json.loads(z)
            old=prior['direct_model_review']
            require(q['no_model_admission_or_rank_change'] and q['sense']==old['sense']
                    and old['preferred_model']==q['protected_preference_retained']
                    and old['retained_model_choices']==q['prior_model_hypotheses_retained'],
                    'cannot silently close protected scenario')
            for j in q['source_evidence']:
                if 'source_filename' not in j:continue
                b=doc(j['source_filename'],j['raw_sha256'])
                for f in j.get('loci',[]):
                    k,l=f['lines']; require(sha('\n'.join(b.decode(errors='replace').splitlines()[k-1:l]).encode())==f['sha256'],'historical source locator moved')
            archive[ident]=q
    require(len(rows)==(2 if lane=='less' else 1) and len(archive)==5,'unexpected measurement')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.execute('create table '+P+'(scope text primary key,payload text not null) without rowid')
            db.executemany('insert into '+T+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            db.executemany('insert into '+P+' values(?,?)',[(k,canon(archive[k])) for k in sorted(archive)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),lexical_readings=len(rows),
                exact_projections=sum(len(q['projection_refs']) for q in rows.values()),protected_scopes_researched=sorted(archive),
                all_prior_hypotheses_and_decisions_retained=True,new_global_certifications=0,rank_frequency_membership_change=False)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();build(a.root,a.lane,a.out)
