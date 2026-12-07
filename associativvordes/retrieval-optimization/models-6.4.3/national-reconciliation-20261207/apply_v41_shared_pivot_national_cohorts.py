#!/usr/bin/env python3
"""Replay exact positively disambiguated shared ancestors and separate documentary holds."""
import argparse,base64,json,os,re,shutil,sqlite3,tarfile,tempfile
from collections import Counter
from html import unescape
from pathlib import Path
from lxml import html
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,RANKS,ARCH
from apply_v35_national_source_roles import GC

BASE={'less':'5db69a1afd87baa8b73ff38ed92bb4cde1bddce51e704ab9cd92c2a77443cd8c',
      'cond':'ba5e280c5e1a210eb231845b3c0fafd30130d6b909580e4334832c411246f52d'}
FILES={
'de-dwds-original-quotation-scopes-complete.jsonl.gz':'947bd8e66b64bfc4923c84d2ff230c52b1a0fa144d0e82e1052f0add747e8d28',
'en-state-date-exact-source-scope.jsonl.gz':'0cc3cc52394e0a7e4904463099212a9e4b0a4dc744d573c1e41f89b03c46f9a6',
'en-v41-mov-motor-exact-reading-proofs.jsonl.gz':'248473f7f1943173187da7a4e021e2c65fcbd22cebec2536726db306deb3f8a7',
'en-v41-mov-motor-scoped-holds.jsonl.gz':'797b009d8f98fecf2e0b442e8b92ef69750bdb215e799d7816bb0dcdb563d443',
'en-v41-state-date-frozen-physical.jsonl.gz':'dcfa66d8e322c028adba2c05d22d755f388087d137187eb76b31f7c5cc554253',
'exact-shared-base-roles.jsonl':'a41356c1c2dc9e4bd1b3d56d8ebc87d1cd9e573ee45feefb1f1eb2ff445f51ba',
'independent-webster-base-witnesses.jsonl':'5f2af468bc018c7adbf51a938acbf7c863c848c9bfc1af066a48e2b4353bc1fd',
'root-exact-market-factor-positive.jsonl':'2e2eb76db0aa56b625d280e3e72835d2b7873daf9e2c86fd645f261b7035efa6',
'unresolved-contrasts.jsonl':'30fd299df2d3dde1eab3e7eaa91b6cf5028ab85466dacd8a5fadab215045fb42'}
T='stage643_v41_exact_shared_primary_pivot_scopes'

def normal(x):return ' '.join(x.split())
def plain(x):return normal(unescape(re.sub(r'<[^>]+>',' ',x)))
def lit(a):
    e=(a.get('etymology_text') or '').strip()
    return e.rsplit('\n',1)[-1] if e.startswith('Etymology tree\n') else e
def build(root,prev,lane,out):
    h=root/'national'; s=h/'v41-proof'
    require(not out.exists() and digest(prev)==BASE[lane] and digest(root/'et11.zip')==ARCH,'baseline drift')
    for f,q in FILES.items():require(digest(s/f)==q,'reviewed evidence drift '+f)
    enc=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(enc)==CACHES['en'] and digest(s/'gcide-0.54.tar.xz')==GC,'original edition drift')
    c={q['line']:q for q in load(enc)}
    for q in load(s/'en-v41-state-date-frozen-physical.jsonl.gz'):
        z=c[q['line']];require(q['raw_base64']==z['raw_base64'] and q['raw_sha256']==z['raw_sha256'],'independent frozen source differs')
    def ed(w,p,i,rh,edition):
        z=c[i];b=base64.b64decode(z['raw_base64'],validate=True)
        a=json.loads(b)
        require(sha(b)==z['raw_sha256']==rh and z['source_sha256']==edition and (a['word'],a['pos'],a['lang_code'])==(w,p,'en'),
                'English case, POS, or original lexical record drift: '+w)
        return a
    def reading(a,i,k,g,allow_dependency=False):
        sl=a['senses'][i]
        require(sl.get('id')==k and sl['glosses']==g and (allow_dependency or not (sl.get('form_of') or sl.get('alt_of'))),
                'typed reading not exact: '+a['word'])
    docs={}; rows={}; gcide={}; shared_hashes=set()
    def document(n,fp):
        require('/' not in n and '\\' not in n,'unscoped original locator')
        k=n,fp
        if k not in docs:
            b=(s/'source'/n).read_bytes();require(sha(b)==fp,'original source changed '+n);docs[k]=b
        return docs[k]
    with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db,tarfile.open(s/'gcide-0.54.tar.xz','r:xz') as tar:
        member_pins={}
        def member(k,pin=None):
            if k not in gcide:
                gcide[k]=tar.extractfile(k).read();member_pins[k]=sha(gcide[k])
            require(not pin or member_pins[k]==pin,'printed original member changed')
            return gcide[k]
        def scope(m,t,ph,o,exact,rh=None):
            require(t in RANKS,'rank-table scope mixing')
            p0=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
            rr=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
            require(sha(p0.encode())==ph and json.loads(p0)['recorded_competitors'][o]==exact and (rh is None or rh==sha(rr.encode())),
                    'current model-specific comparison drift: '+m)
        def witness(sc,si,m,ph,w=None,f=None,g=None):
            z=db.execute('select m.sense_id,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.id=?',(sc,)).fetchone()
            require(z and (si is None or si==z[0]) and z[1]==m and sha(z[2].encode())==ph,'active exact first-formative witness drift '+str(sc))
            j=json.loads(z[2]);require((w is None or j['word']==w) and (f is None or j['documented_first_component']==f)
                                        and (g is None or j.get('gloss')==g),'old scope sense substituted')
        def add(m,q,ref,slug,kind,language,method,table='stage643_model_rank'):
            require(ref==q['word']+'\t'+q['pos'],'typed comparator required')
            k=m,ref,slug
            if k not in rows:
                rows[k]=dict(lane=lane,language=language,word=q['word'],pos=q['pos'],classification=kind,projection_refs=[],
                             membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True,
                             independent_evidence_scope=method)
            a=rows[k]
            require(a['classification']==kind and a['independent_evidence_scope']==method
                    and not any(i['rank_table']==table for i in a['projection_refs']),'duplicate competing proof requires explicit adjudication')
            a['projection_refs'].append(q|dict(rank_table=table))
        # Confirm original printed historical bases independently of exact target glosses.
        for q in load(s/'independent-webster-base-witnesses.jsonl'):
            b=member(q['member'],q['member_sha256'])
            for z in q['records']:
                x=z['raw_latin1'].encode('latin1')
                require(sha(x)==z['record_sha256'] and x in b and (a:=b.index(x))>=0
                        and (b[:a].count(b'\n')+1,b[:a+len(x)].count(b'\n')+1)==(z['start_line'],z['end_line']),'independent dictionary pivot not rejoined')
                shared_hashes.add(z['record_sha256'])
        for filename,method in [('en-v41-mov-motor-exact-reading-proofs.jsonl.gz','independent_printed_motor_noun_exact_mechanical_or_vehicle_branch'),
                                ('en-v41-mov-motor-scoped-holds.jsonl.gz','separate_motor_source_reading_hold'),
                                ('exact-shared-base-roles.jsonl','independent_base_printed_webster_and_exact_live_formation'),
                                ('unresolved-contrasts.jsonl','separate_unresolved_source_reading')]:
            for q in load(s/filename):
                if q['lane']!=lane:continue
                m=q['model'];v=q['pool_record']
                require(q['source_scope_only'] and not any(q[k] for k in ('frequency_changed','rank_changed','membership_admitted')),
                        'broader role than documented')
                scope(m,'stage643_model_rank',q['pool_sha256'],q['pool_ordinal'],v)
                a=ed(q['word'],q['pos'],q['source_line'],q['source_row_sha256'],q['source_edition'])
                reading(a,q['source_slot'],q['source_sense'],q['source_glosses'],allow_dependency='hold' in method or 'unresolved' in method)
                tp=[dict(name=z['name'],args=z.get('args',{})) for z in a.get('etymology_templates',[])]
                require(lit(a)==q['literal_formation'] and all(z in tp for z in q['templates']),
                        'literal morphological etymology changed')
                if w:=q.get('indexed_base_distinguished_not_alias'):
                    witness(w['scope'],None,m,w['sha256'],'motor',g=w['gloss'])
                if w:=q.get('exact_active_model_witness'):
                    witness(w['id'],w['sense'],m,w['sha256'],w['word'],w['first'])
                if x:=q.get('external_historical_noun_witness'):
                    b=member(x['member'],x['member_sha256'])
                    for z in x['loci'].values():
                        o=z['byte_start'];require(sha(b[o:o+z['byte_length']])==z['raw_sha256'],'exact mechanical noun printed article not pinned')
                if x:=q.get('independent_base_proof'):
                    member(x['member'],x['member_sha256'])
                    require(q['no_equivalent_active_sense_implied'] and all(z['record_sha256'] in shared_hashes for z in x['records']),
                            'base paper source relation cannot be substituted')
                kind=q.get('disposition') or q.get('review_kind') or 'hold:'+q['hold_group']
                if 'hold' in method and not kind.startswith('hold'):kind='hold:'+kind
                add(m,q,v[1],q['source_sense'] or f'line:{q["source_line"]}:slot:{q["source_slot"]}',kind,'en',method)
        for q in load(s/'root-exact-market-factor-positive.jsonl'):
            locks=[j for j in q['lane_locks'] if j['lane']==lane]
            if not locks:continue
            j,=locks;m=q['model']; v=j['record']
            require(q['no_admission_no_frequency_no_ranking'] and q['other_source_readings_left_intact']
                    and j['parent_meaning_not_identified_with_target'],'source range broadened')
            scope(m,j['rank_table'],j['pool_sha256'],j['ordinal'],v,j['rank_payload_sha256'])
            w=j['active_exact_older_route'];witness(w['scope'],w['sense'],m,w['sha256'],w['word'],w['first'])
            a=ed(q['word'],q['pos'],q['source_line'],q['source_row_sha256'],q['source_edition'])
            reading(a,q['source_slot'],q['source_sense'],q['source_glosses'])
            require(normal(a.get('etymology_text',''))==q['source_literal_formation'],'literal entire etymology changed')
            for z in q['independent_printed_sources']:
                b=member(z['member']);o=z['offset'];y=b.find(b'<ent>',o+1);src=b[o:y if y!=-1 else len(b)]
                require(sha(src)==z['sha256'] and all(x.casefold() in plain(src.decode('latin1')).casefold() for x in z['matched_fragments']),
                        'exact archived historical meaning no longer pinned')
            add(m,q|dict(lane_locks=locks),v[1],q['source_sense'],q['scope_status'],'en','independent_exact_printed_market_factor_positive_branch')
        for q in load(s/'en-state-date-exact-source-scope.jsonl.gz'):
            if q['lane']!=lane:continue
            m=q['model']; v=q['prior_exact_record']; z=q['source']
            require(q['current_base_not_replaced_or_sense_reassigned'] and q['guard'].startswith('independent_source_role_only'),
                    'base replaced')
            scope(m,'stage643_model_rank',q['recorded_pool_sha256'],q['exact_rank_ordinal'],v)
            a=ed(q['word'],q['pos'],z['line'],z['raw_sha256'],z['source_sha256'])
            require(z['exact_formation'] in a.get('etymology_text','') and all(x in a.get('etymology_templates',[]) for x in z['templates']),
                    'state/date exact native analysis drift')
            for w in q['current_base_anchors_by_unchanged_id']:witness(w['id'],w['sense'],m,w['sha256'],w['word'],w['first'])
            for j in q['exact_slots']:
                status=j['source_role']
                require(status in ('documented_exact_morphology_only','held'),'unknown proof role')
                for t in j['historical_sources']:
                    b=member(t['member'],t['member_sha256'])
                    o=t['offset0'];require(sha(b[o:o+t['length']])==t['raw_sha256'],'exact historical donor excerpt drift')
                for t in j['current_dictionary_sources']:document(t['raw_file'],t['raw_sha256'])
                for t in j['slots']:
                    reading(a,t['slot'],t['sense_id'],t['gloss'],allow_dependency=status=='held')
                    k=q|dict(exact_slots=[j|dict(slots=[t])])
                    add(m,k,v[1],t['sense_id'] or f'line:{z["line"]}:slot:{t["slot"]}',
                        j['classification'] if status!='held' else 'hold:'+j['classification'],'en','exact_state_date_polysemy_independent_historical_route')
        dwds={}
        for q in load(s/'de-dwds-original-quotation-scopes-complete.jsonl.gz'):
            if q['lane']!=lane:continue
            m,t,ref=q['model'],q['rank_table'],q['exact_typed_reference']
            require(q['mutation_policy']=='no_admission_frequency_rank_mutation_or_untyped_reinterpretation','broader German role change')
            for j in q['pool_locks']:scope(m,t,q['pool_sha256'],j['source_rank_ordinal'],j['source_rank_record'],q['confirmed_current_rank_record_sha256'])
            for j in q['active_exact_first_formative_anchors']:witness(j['scope'],j['sense'],m,j['membership_payload_sha256'],j['word'],j['first'])
            j,=q['sources'];k=j['raw_file'];b=document(k,j['raw_sha256'])
            if k not in dwds:
                node=html.parse(str(s/'source'/k))
                dwds[k]=(
                    [(v.sourceline,normal(v.text_content()).split(', ')[0]) for v in node.xpath('//h1')],
                    [(v.sourceline,normal(v.text_content())) for v in node.xpath("//*[contains(@class,'dwdswb-ft-block') and ./*[contains(@class,'dwdswb-ft-blocklabel')]]")],
                    [(v.sourceline,normal(v.getparent().text_content()),[a.get('href') for a in v.getparent().xpath('.//a[@href]')])
                     for v in node.xpath("//*[contains(@class,'dwdswb-beleg') and not(.//*[contains(@class,'dwdswb-beleg')])]")])
            hd,bb,cc=dwds[k];pos={'noun':'substantiv','adj':'adjektiv','verb':'verb'}[q['pos']]
            require((j['head_line'],q['word']) in hd and pos in bb[0][1].casefold() and (j['line'],j['matched_text'],j['original_urls']) in cc,
                    'exact German attributed quotation, head or part of speech drift')
            require(all(tuple(p) in bb for p in j.get('secondary_formation_blocks',[])), 'secondary structural provenance changed')
            add(m,q,ref,'de-dwds-original:'+j['raw_sha256']+':'+str(j['line']),q['status'],'de','exact_head_pos_original_published_quotation',t)
    require(rows and all(len(q['projection_refs']) in (1,2) for q in rows.values()),'no evidence or rank table repetitions')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(prev,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+T+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),lexical_readings=len(rows),
                exact_projections=sum(len(q['projection_refs']) for q in rows.values()),by_language=dict(Counter(q['language'] for q in rows.values())),
                independently_documented_by_source=dict(Counter(q['independent_evidence_scope'] for q in rows.values())),
                exact_holds=sum(q['classification'].startswith('hold:') for q in rows.values()),
                new_global_certifications=0,rank_frequency_membership_change=False)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','prev','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();build(a.root,a.prev,a.lane,a.out)
