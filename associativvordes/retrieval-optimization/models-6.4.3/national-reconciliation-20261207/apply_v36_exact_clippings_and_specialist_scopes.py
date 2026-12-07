#!/usr/bin/env python3
"""Replay exact typed root-deformation guards and technical source scopes."""
import argparse,base64,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from collections import Counter
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,RANKS,ARCH

BASE={'less':'3be4142c926793dbda711a4fca92dfdc4a323485ce9f040c311caf7d7835fd60',
      'cond':'837b58b56ab3e6cd8b44dda649940e502ba44ca1d1b6c97eb622e8cb595a554c'}
TABLE='stage643_v36_exact_specialist_morphology_readings'
GUARDS='stage643_v36_verified_typed_deformation_rank_guards'
FILES={'whole-closure-effects.json':'a78067a0eb66be2c92a4b88d93691ce3f4120e07454dd967e35275e00c15e1ab',
       'whole-closure-inventory.json':'8d5ff5e183a633c4a2f247adc55b3353d8e0d417a40afd087da706351384c619',
       'de-hochvakuum-exact-specialist-role.jsonl':'9fc4dfcdd06d9694a1cbd7a08cc0807c1f243b583b9b26ae018848f8038a0c8a',
       'exact-technical.jsonl':'d4861a290890c46f9f646e48612ed3b85a21e8c29b7d1553a6623030cc725957'}
TARGETS={'libtard':'stage643:model:liber:en:latin-pivot:libertas','emocore':'stage643:model:mov:en:prefix:out:ex'}

def build(root,owner,lane,out):
    h=root/'national'; s=h/'v36-proof'; p=h/'live-v35'/f'{lane}.sqlite'
    require(not out.exists() and digest(p)==BASE[lane] and digest(root/'et11.zip')==ARCH,'baseline or archive drift')
    for f,v in FILES.items():require(digest(s/f)==v,'reviewed evidence drift '+f)
    inv=json.loads((s/'whole-closure-inventory.json').read_bytes())
    proof=json.loads((s/'whole-closure-effects.json').read_bytes())
    require(proof['full_source_inventory_sha256']==FILES['whole-closure-inventory.json']
            and digest(owner)==proof['owner_db_sha256'] and inv['total_source_lines']==1499161,'snapshot drift')
    ep=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(ep)==CACHES['en'],'English physical edition drift')
    raw={x['line']:x for x in load(ep)}
    def source(i,z):
        x=raw[i];b=base64.b64decode(x['raw_base64'],validate=True)
        require(sha(b)==z==x['raw_sha256'] and x['source_sha256']==inv['source_sha256'],'physical source row drift')
        return json.loads(b)
    expected={(x['word'],x['line']):x for x in inv['heads']}
    require(set(expected)=={('libtard',543044),('libtard',543045),('emocore',324825)},'head/POS inventory incomplete')
    for (w,i),q in expected.items():
        a=source(i,q['sha256'])
        require((a['word'],a['pos'],a['lang_code'],a['etymology_text'],a['senses'])==(w,'noun','en',q['etymology'],q['senses'])
                and len(a['senses'])==1 and not a['senses'][0].get('form_of') and not a['senses'][0].get('alt_of'),'clipping HEAD inventory drift')
        if w=='libtard':
            long='liberal' if i==543044 else 'libertarian'
            require('liber' not in w and f'lib (“{long}”) + -tard' in a['etymology_text'],'liber no longer clipped in whole noun entry')
        else:
            require('emo(tional) + -core' in a['etymology_text'] and 'mov' not in w,'mov word root not proven reduced')
    with zipfile.ZipFile(root/'et11.zip') as ar:
        for q in proof['archive_audit']:
            b=ar.read('database/'+q['record_type']+'.jsonl')
            require(sha(b)==q['sha256'] and not any(w.encode() in b.lower() for w in TARGETS),'archived source identity was suppressed')
    with sqlite3.connect(owner.resolve().as_uri()+'?mode=ro',uri=True) as db:
        for t in ('owner_decision','catalog_decision'):
            for w in TARGETS:
                require(not db.execute('select 1 from '+t+' where instr(lower(payload),?) limit 1',(w,)).fetchone(),'owner decision overlap')
    outrows={}; changes={}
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
            z=db.execute('select m.sense_id,b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(sc,)).fetchone()
            require(z and z[:2]==(si,m) and sha(z[2].encode())==ph and (j:=json.loads(z[2]))['word']==w and j['documented_first_component']==f,
                    'exact active root witness drift')
        def add(m,ref,slug,q,kind,lang):
            k=(m,ref,slug)
            if k not in outrows:
                outrows[k]=dict(lane=lane,language=lang,word=q['word'],pos=q['pos'],classification=kind,projection_refs=[],
                                membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
            outrows[k]['projection_refs'].append(q)
        for q in proof['effects']:
            if q['lane']!=lane:continue
            w,m,t=q['word'],q['model'],q['rank_table'];d=q['proposed_remove'];v=d['row']
            require(TARGETS[w]==m and q['only_rank_pool_scope'] and not q['frequency_or_membership_mutation']
                    and v[:2]==['external',w+'\tnoun'] and q['prior_matches']==0,'guard may not alter broader comparator')
            require(not db.execute("select 1 from lexical_identity where language='en' and lower(word)=?",(w,)).fetchone(),'lexical identity collision')
            for z in ('residual','intake_identity','owner_model_resolution','direct_model_review','stage643_owner_scope_reapplication','stage643_prior_frontier_bound'):
                require(not db.execute('select 1 from '+z+' where instr(lower(payload),?) limit 1',(w,)).fetchone(),'protected or prior historical scope matches')
            p0,r=rank(m,t,q['pool_sha256'],d['ordinal'],v,q['rank_sha256'])
            v=[z for z in p0['recorded_competitors'] if z==v]
            require(len(v)==1,'ambiguous typed rank slot')
            v,=v
            arr=p0['recorded_competitors']
            for o in q['separate_untyped_retained']:require(arr[o['ordinal']]==o['row'] and o['row'][:2]==['external',w],'pending bare spelling comparator')
            require(not r['open_prior_competitors'] and not p0['global_certified'] and not r['global_certified']
                    and p0['strict_recorded_representative'] is None and p0['documented_representative'] is None
                    and q['representative_status_before']==p0['status']==q['representative_status_after'],
                    'cannot infer unchanged representative status')
            k=v[1:3]
            require(r['open_external_competitors'].count(k)==1,'exact external rank key unavailable')
            r['open_external_competitors'].remove(k);arr.remove(v)
            previous=p0['unbounded_or_overlapping_recorded_competitors']
            require(len(previous)==q['overlap_before'] and all(z in arr or z==v for z in previous),
                    'snapshotted overlap cohort changed')
            over=[z for z in previous if z!=v]
            require(over==q['surviving_overlaps'] and len(over)==q['overlap_after'] and len(arr)==q['recorded_after'],
                    'unexpected intervention in rank')
            p0['unbounded_or_overlapping_recorded_competitors']=over
            changes[m,t]=(p0,r,q|dict(language='en',target_model=m,exact_removed_comparison_rows=[v]))
        for q in load(s/'exact-technical.jsonl'):
            if q['lane']!=lane:continue
            m,t=q['model'],q['rank_table'];v=q['pool_record']
            require(q['only_source_scope'] and not any(q[k] for k in ('frequency_changed','membership_changed','rank_changed')),'technical evidence broader than sense')
            rank(m,t,q['pool_sha256'],q['pool_ordinal'],v)
            a=source(q['source_line'],q['source_row_sha256']); z=a['senses'][q['source_slot']]
            require((a['word'],a['pos'],z.get('id'),z['glosses'])==(q['word'],q['pos'],q['source_sense'],q['source_glosses'])
                    and not z.get('form_of') and not z.get('alt_of') and v[:2]==['external',q['word']+'\t'+q['pos']],
                    'precise technical lexical source drift')
            for j in q['base_witnesses']:witness(j['scope'],j['sense'],m,j['membership_payload_sha256'],q['active_documented_base_word'],j['first_component'])
            add(m,v[1],q['source_sense'] or f'line:{q["source_line"]}:slot:{q["source_slot"]}',q,q['review_kind'],'en')
        for q in load(s/'de-hochvakuum-exact-specialist-role.jsonl'):
            if q['lane']!=lane:continue
            require(lane=='cond' and q['word']=='Hochvakuum' and q['pos']=='noun','other German proof or lane drift')
            m,t=q['model'],q['rank_table']
            for z in q['pool_locks']:rank(m,t,q['pool_sha256'],z['source_rank_ordinal'],z['source_rank_record'],q['confirmed_current_rank_record_sha256'])
            for j in q['active_exact_first_formative_anchors']:witness(j['scope'],j['sense'],m,j['membership_payload_sha256'],j['word'],j['first'])
            for j,term in zip(q['sources'],('Hochvakuum 10<sup>-3</sup>','<b>Hochvakuum</b>','Bedeutung-1a'),strict=True):
                f=s/'de-raw'/j['raw_file'];b=f.read_bytes()
                require(sha(b)==j['raw_sha256'] and term in b.decode().splitlines()[j['definition_line']-1],'specialist original head/POS/unit footprint drift')
            add(m,q['exact_typed_reference'],'de-vacuum-standard-range:10^-3-to-10^-7-mbar',q,q['status'],'de')
    require(len(changes)==4 and outrows,'both exact word/POS guards required in each view')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.execute('create table '+GUARDS+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(outrows[k])) for k in sorted(outrows)])
            for (m,t),(p0,r,q) in sorted(changes.items()):
                db.execute('update '+t+' set payload=? where model=?',(canon(r),m))
                db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(p0),t,m))
                db.execute('insert into '+GUARDS+' values(?,?,?)',(t,m,canon(q)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),technical_proof_rows=len(outrows),
                technical_rows_by_language=dict(Counter(q['language'] for q in outrows.values())),exact_typed_rank_roles_removed=2,
                projected_rank_write_count=4,untagged_emocore_preserved=True,global_certifications=0,
                rank_winner_frequency_membership_change=False)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','owner','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();build(a.root,a.owner,a.lane,a.out)
