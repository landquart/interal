#!/usr/bin/env python3
"""Replay exact positively disambiguated shared ancestors and separate documentary holds."""
import argparse,base64,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile
from collections import Counter
from html import unescape
from pathlib import Path
from lxml import html
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,RANKS,ARCH
from apply_v35_national_source_roles import GC

BASE={'less':'7fb3ceeb680bf5c4066e2ae67623ce0e37e7649156a42dc6d6876304f28f961e',
      'cond':'62247886cfc1a3d3a6f0b7ec00abe0efe9609e85bd358406fd379551a312e504'}
FILES={
'de-specialist-crosssource-scopes.jsonl.gz':'20022af43dcdb03f1689b21ba4542aeb78c24717bf3a2214b5993a547757e545',
'exact-national-source-roles.jsonl':'8a86ea3d66bc713b733ed57c0dd5ad5f79e05aec08df28340eee88a7a526240a',
'exact-new-families.jsonl':'cf1a628acccb7baf288a04c2cdf3e85a3771c349dbd164ac7e45ed2cc6eb0604',
'independent-webster-base-witnesses.jsonl':'884b107377e2968f44f41ce17f7346d3b219ade9e797ea094a7c3b93102c9375',
'root-exact-emotion-motive-completion-liberty.jsonl':'9ed3409409f759399dc10016f41929cad42817db2fa2a11855f816a4cfd85978',
'unresolved-contrasts.jsonl':'8161e884cd66f97415dd5a8fd3b460e06f28ddafb46d2bf43ed07ee318e9fb0a',
'negative-cohort-exact-source-roles.jsonl':'e837916d0914a8510d739e3882562b3825345b4b73c4087353a00dbd225910d3'}
T='stage643_v42_exact_native_first_event_roles'

def normal(x):return ' '.join(x.split())
def plain(x):return normal(unescape(re.sub(r'<[^>]+>',' ',x)))
def lit(a):
    e=(a.get('etymology_text') or '').strip()
    return e.rsplit('\n',1)[-1] if e.startswith('Etymology tree\n') else e
def build(root,prev,lane,out):
    h=root/'national'; s=h/'v42-proof'
    require(not out.exists() and digest(prev)==BASE[lane] and digest(root/'et11.zip')==ARCH,'baseline drift')
    for f,q in FILES.items():require(digest(s/f)==q,'reviewed evidence drift '+f)
    enc=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(enc)==CACHES['en'] and digest(s/'gcide-0.54.tar.xz')==GC,'original edition drift')
    c={q['line']:q for q in load(enc)}
    original_queue={sha(canon(q).encode()):q for q in load(root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz') if q['language']=='en'}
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
        for filename,method in [('exact-new-families.jsonl','reviewed_historical_pivot_and_active_exact_source'),
                                ('unresolved-contrasts.jsonl','separate_unresolved_source_reading')]:
            for q in load(s/filename):
                if q['lane']!=lane:continue
                m=q['model'];v=q['pool_record']
                require(q['source_scope_only'] and not any(q[k] for k in ('frequency_changed','rank_changed','membership_admitted')),
                        'broader role than documented')
                scope(m,'stage643_model_rank',q['pool_sha256'],q['pool_ordinal'],v)
                a=ed(q['word'],q['pos'],q['source_line'],q['source_row_sha256'],q['source_edition'])
                reading(a,q['source_slot'],q['source_sense'],q['source_glosses'],allow_dependency='unresolved' in method)
                tp=[dict(name=z['name'],args=z.get('args',{})) for z in a.get('etymology_templates',[])]
                require(lit(a)==q['literal_formation'] and all(z in tp for z in q['templates']),
                        'literal morphological etymology changed '+q['word'])
                if w:=q.get('exact_active_model_witness'):
                    witness(w['id'],w['sense'],m,w['sha256'],w['word'],w['first'])
                for x in q.get('independent_base_proofs',[]):
                    member(x['member'],x['member_sha256'])
                    require(all(z['record_sha256'] in shared_hashes for z in x['records']),
                            'base paper source relation cannot be substituted')
                kind=q.get('review_kind') or 'hold:separate_exact_contrast'
                add(m,q,v[1],q['source_sense'] or f'line:{q["source_line"]}:slot:{q["source_slot"]}',kind,'en',method)
        for q in [*load(s/'exact-national-source-roles.jsonl'),*load(s/'negative-cohort-exact-source-roles.jsonl')]:
            if q['lane']!=lane:continue
            m=q['model']; ref=q['reference']; info=q['original_link']
            require(q['target_model']==m and info['model']==m and info['reference']==ref and q['source_scope_only']
                    and not any(q[k] for k in ('frequency_changed','rank_changed','membership_admitted')),
                    'broader role than documented')
            raw=original_queue[q['queue_record_sha256']]
            require((raw['model'],raw['reference'],raw['kind'])==(m,ref,'external')
                    and raw['possible_origins'][info['origin_index']]['word']==q['word'],'old competing scope does not resolve')
            pp=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
            rr=[(i,x) for i,x in enumerate(json.loads(pp)['recorded_competitors']) if x[:2]==['external',ref]]
            k,v=rr[0];require(len(rr)==1 and v[3]==info['ceiling'],'exact lexical role changed from V41 queue')
            a=ed(q['word'],q['pos'],q['source_line'],q['source_row_sha256'],q['source_edition'])
            state=q['review_kind']
            reading(a,q['source_slot'],q['source_sense'],q['source_glosses'],allow_dependency='hold' in state)
            require(lit(a)==q['literal_formation'] or (a.get('etymology_text') or '').strip()==q['literal_formation'],'literal source changed '+q['word'])
            for w in q['all_exact_active_model_witnesses']:witness(w['id'],w['sense'],m,w['sha256'],w['word'],w['first'])
            for x in q['independent_base_proof']:
                if 'member' in x:
                    b=member(x['member'],x['member_sha256'])[x['offset']:x['end']]
                    require(sha(b)==x['record_sha256'] and all(z.casefold() in plain(b.decode('latin1')).casefold() for z in x['verified_source_locator_terms']),
                            'exact original printed dictionary reading not replayable')
                else:
                    b=document(x['file'],x['sha256']); require(x['verified_source_selector'] in b.decode(),'other historical source mismatch')
            add(m,q|dict(now_exact_rank_ordinal=k,now_exact_pool_sha256=sha(pp.encode())),ref,
                q['source_sense'] or f'line:{q["source_line"]}:slot:{q["source_slot"]}',state if 'hold' not in state else 'hold:'+state,'en','exact_historical_and_technical_primary_role')
        for q in load(s/'root-exact-emotion-motive-completion-liberty.jsonl'):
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
            add(m,q|dict(lane_locks=locks),v[1],q['source_sense'],q['scope_status'],'en','independent_exact_printed_new_semantic_branch')
        parsed={}
        for q in load(s/'de-specialist-crosssource-scopes.jsonl.gz'):
            if q['lane']!=lane:continue
            m,t,ref=q['model'],q['rank_table'],q['exact_typed_reference']
            require(q['mutation_policy']=='no_admission_frequency_rank_mutation_or_untyped_reinterpretation','broader German role change')
            for j in q['pool_locks']:scope(m,t,q['pool_sha256'],j['source_rank_ordinal'],j['source_rank_record'],q['confirmed_current_rank_record_sha256'])
            for j in q['active_exact_first_formative_anchors']:witness(j['scope'],j['sense'],m,j['membership_payload_sha256'],j['word'],j['first'])
            for j in q['sources']:
                k=j['raw_file'];b=document(k,j['raw_sha256'])
                if j.get('raw_extracted_file'):
                    bb=document(j['raw_extracted_file'],j['extracted_sha256'])
                else:bb=b
                if b.startswith(b'%PDF'):
                    if k not in parsed:parsed[k]=subprocess.check_output(['pdftotext','-layout',str(s/'source'/k),'-'])
                    require(parsed[k]==bb,'original exact technical document extraction drift '+q['word'])
                if j.get('matched_text'):
                    line=bb.decode(errors='replace').splitlines()[j['line']-1]
                    require(j['matched_text'] in line or j['matched_text'] in unescape(re.sub(r"<[^>]*>","",line)),
                        'exact German institution or lexical context absent '+q['word'])
                elif j.get('definition_line'):
                    node=html.parse(str(s/'source'/k))
                    require(j['url'] in [a.get('href') for a in node.xpath('//link[@rel="canonical"]')] and
                            any(v.sourceline==j['definition_line'] for v in node.xpath('//*[@id="bedeutungen" or @id="bedeutung"]//*')),
                            'German base source role missing '+q['word'])
            j=q['sources'][0]
            add(m,q,ref,'de-specialist:'+j['raw_sha256']+':'+str(j.get('line',j.get('definition_line'))),q['status'],'de','precise_original_specialized_german_sense',t)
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
