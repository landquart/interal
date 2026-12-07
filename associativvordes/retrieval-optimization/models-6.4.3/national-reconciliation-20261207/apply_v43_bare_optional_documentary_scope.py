#!/usr/bin/env python3
"""Replay optional exact source witnesses without assigning POS to old comparators."""
import argparse,base64,json,os,re,shutil,sqlite3,tarfile,tempfile
from collections import Counter
from html import unescape
from pathlib import Path
from lxml import html
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,RANKS,ARCH
from apply_v35_national_source_roles import GC

BASE={'less':'c32a18fd490d0cb34260178299f879c9f8e334fb75778ef57eec3b4c9332c074',
      'cond':'5f39c9b9d3345e56f45870e8023db8bbe02c4049a9f0fdea8b926969c16b3ebc'}
FILES={
'de-optional-bare-source-witnesses.jsonl.gz':'9c91b4559f16d9e6a37557c7d531e6e4a06ace40215e509943847b8c6ee025f8',
'de-v43-physical-dictionary-rows.jsonl.gz':'5691a2743b014dba17cfc44cdc9014884572bd82b4af0b45b7f6e0ffa2dab917',
'en-a-independent-webster-witnesses.jsonl.gz':'de4dc458e3c507b631161f56ded5da0cd825de754cf995ca509aa8f8c9a66ad5',
'en-a-new-documentary-witnesses.jsonl.gz':'f70bcfce8cc94c48cfce0709c327aca8b1f1ebd83f8ea59a6d3c839f3a184b20',
'en-b-exact-documentary-source-roles.jsonl.gz':'1d9c2bdc46a8611fd4df53e546fe82bc7228ef9c1f63688c6bd4b98cba104134'}
T='stage643_v43_optional_bare_or_historical_source_loci'
def normal(x):return ' '.join(x.split())
def plain(x):return normal(unescape(re.sub(r'<[^>]+>',' ',x)))
def lit(a):
    s=(a.get('etymology_text') or '').strip()
    return s.rsplit('\n',1)[-1] if s.startswith('Etymology tree\n') else s
def build(root,prev,lane,out):
    h=root/'national'; s=h/'v43-proof'
    require(not out.exists() and digest(prev)==BASE[lane] and digest(root/'et11.zip')==ARCH,'baseline drift')
    for f,q in FILES.items():require(digest(s/f)==q,'reviewed evidence drift '+f)
    enc=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    require(digest(enc)==CACHES['en'] and digest(s/'gcide-0.54.tar.xz')==GC,'original edition drift')
    c={q['line']:q for q in load(enc)}
    de={q['line']:q for q in load(s/'de-v43-physical-dictionary-rows.jsonl.gz')}
    qi={sha(canon(q).encode()):q for q in load(root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz') if q['language']=='en'}
    def read(q):
        z=c[q['source_line']];b=base64.b64decode(z['raw_base64'],validate=True)
        a=json.loads(b);t=a['senses'][q['source_slot']]
        require(sha(b)==z['raw_sha256']==q['source_row_sha256'] and z['source_sha256']==q['source_edition']
                and (a['word'],a['pos'],a['lang_code'],t.get('id'),t['glosses'])==(q['word'],q['pos'],'en',q['source_sense'],q['source_glosses'])
                and lit(a)==q['literal_formation'],'English exact frozen source drift '+q['word'])
        return a,t
    docs={}; rows={}; gcide={}; shared=set(); base_pins={}
    def doc(n,fp):
        require('/' not in n and '\\' not in n,'unscoped original locator')
        k=n,fp
        if k not in docs:
            b=(s/'source'/n).read_bytes();require(sha(b)==fp,'original source changed '+n);docs[k]=b
        return docs[k]
    with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db,tarfile.open(s/'gcide-0.54.tar.xz','r:xz') as tar:
        def member(k,pin):
            if k not in gcide:
                gcide[k]=tar.extractfile(k).read();base_pins[k]=sha(gcide[k])
            require(base_pins[k]==pin,'printed original member changed')
            return gcide[k]
        def pool(m,t,ph,rh=None):
            require(t in RANKS,'rank-table scope mixing')
            p0=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
            rr=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
            require(sha(p0.encode())==ph and (rh is None or rh==sha(rr.encode())),'original independent comparator pool changed')
            return json.loads(p0)['recorded_competitors']
        def witness(sc,si,m,ph,w=None,f=None,g=None):
            z=db.execute('select m.sense_id,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.id=?',(sc,)).fetchone()
            require(z and (si is None or si==z[0]) and z[1]==m and sha(z[2].encode())==ph,'active exact first-formative witness drift '+str(sc))
            j=json.loads(z[2]);require((w is None or j['word']==w) and (f is None or j['documented_first_component']==f)
                                        and (g is None or j.get('gloss')==g),'indexed meaning substituted')
        def check_origin(key,expected,oi,w):
            q=qi[key]
            require((q['model'],q['kind'],q['reference'])==expected and q['possible_origins'][oi]['word']==w,
                    'original scope or historical origin lookup changed')
        def add(model,word,kind,ref,slug,src,category,klass):
            require(ref is None or ('\t' not in ref and ref==word),'not a literal independent bare reference')
            k=(model,kind,ref or '',word,slug)
            require(k not in rows,'ambiguous or duplicate optional source-only role')
            rows[k]=dict(lane=lane,language=category,word=word,original_reference=ref,original_reference_POS=None,kind=kind,
                         scope_status=klass,source_details=src,rank_changed=False,membership_admitted=False,frequency_changed=False,
                         typed_binding_created=False,untyped_identity_resolved=False,keep_alternate_readings=True)
        for q in load(s/'en-a-independent-webster-witnesses.jsonl.gz'):
            b=member(q['member'],q['member_sha256'])
            for z in q['records']:
                x=z['raw_latin1'].encode('latin1')
                require(sha(x)==z['record_sha256'] and x in b and (a:=b.index(x))>=0
                        and (b[:a].count(b'\n')+1,b[:a+len(x)].count(b'\n')+1)==(z['start_line'],z['end_line']),'independent printed base scope drift')
                shared.add(z['record_sha256'])
        for q in load(s/'en-a-new-documentary-witnesses.jsonl.gz'):
            if q['lane']!=lane:continue
            w,m,ref=q['word'],q['model'],q['original_bare_reference'];r=q['nearest_exact_independent_bare_scope']
            require(r['kind']=='external' and r['ref']==ref and q['no_typed_or_bare_scope_equivalence_inferred']
                    and not any(q[k] for k in ('frequency_changed','rank_changed','membership_admitted','rank_mutation_safe')),
                    'bare comparator treated as equivalent to typed evidence')
            check_origin(q['original_queue_sha256'],(m,'external',ref),q['original_queue_origin_index'],w)
            p=pool(m,'stage643_model_rank',r['pool_sha256'])
            u=p[r['rank_ordinal']];require(u[:2]==['external',ref] and u[2:]==[r['old_F_upper'],r['current_F_upper']],'current bare comparator changed')
            for z in q['independent_printed_witnesses']:
                member(z['member'],z['member_sha256'])
                require(all(x['record_sha256'] in shared for x in z['records']),'exact independent base not found')
            z=q.get('exact_active_model_witness')
            if z:witness(z['scope'],z['sense'],m,z['membership_payload_sha256'],z['word'],z.get('first',z.get('first_component')))
            a,t=read(q)
            tp=[dict(name=z['name'],args=z.get('args',{})) for z in a.get('etymology_templates',[])]
            require(all(z in tp for z in q['templates']),'literal current provenance drift')
            add(m,w,'external',ref,t.get('id') or f'line:{q["source_line"]}:slot:{q["source_slot"]}',q,'en','new_optional_pinned_source_reading')
        for q in load(s/'en-b-exact-documentary-source-roles.jsonl.gz'):
            if q['lane']!=lane:continue
            w,m,k,ref=q['word'],q['model'],q['kind'],q['reference']; l=q['original_link']; legacy=q['legacy_untyped_origin']
            require(q['source_scope_only'] and q['no_equivalent_active_sense_implied'] and not any(q[x] for x in
                    ('frequency_changed','rank_changed','membership_admitted','corpus_bound','typed_binding_created')),
                    'historical source role not confined')
            check_origin(q['queue_record_sha256'],(m,k,ref),l['origin_index'],w)
            for x in legacy['current_rank_locators']:
                rr=pool(m,x['rank_table'],x['pool_sha256'])
                require(x['rank_matches'] and all(rr[j['ordinal']]==j['row'] for j in x['rank_matches'])
                    and all(rr[j['ordinal']]==j['row'] for j in x['matching_current_typed_rank']),
                    'old comparator/typed counterpart quietly replaced')
            if k!='external':
                historical=legacy['exact_historical_origin']
                require(ref is None and historical['record']['word']==w and historical['origin_model']==m,
                        'bare anonymous spelling guessed')
            for word,anchors in q['active_model_base_context']:
                for x in anchors:witness(x['id'],x['sense'],m,x['sha256'],x['word'],x['first'])
            for x in q['independent_base_proof']:
                b=member(x['member'],x['member_sha256'])[x['offset']:x['end']]
                require(sha(b)==x['source_record_sha256'] and
                        x['verified_source_locator'].casefold() in plain(b.decode('latin1')).casefold(),'exact original printed source not replayable')
            a,t=read(q)
            add(m,w,k,ref,t.get('id') or f'line:{q["source_line"]}:slot:{q["source_slot"]}',q,'en','new_optional_exact_historical_source_reading' if k!='external' else 'new_optional_pinned_source_reading')
        for q in load(s/'de-optional-bare-source-witnesses.jsonl.gz'):
            if q['lane']!=lane:continue
            m,w=q['model'],q['bare_reference']
            require(q['bare_reference_pos'] is None and q['casefold_alias_not_identity'] and q['preserve_alternate_readings'] and
                    all(q[k] for k in ('forbid_frequency_mutation','forbid_membership_mutation','forbid_rank_mutation')),
                    'case folding was incorrectly treated as lexical identity')
            for x in q['documentary_edges']:
                p=pool(m,x['rank_table'],x['pool_payload_sha256'],x['rank_payload_sha256'])
                for j in x['exact_bare_locks']:
                    require(p[j['source_rank_ordinal']]==j['source_rank_record'] and j['source_rank_record'][:2]==['external',w],
                            'bare scope compared as typed')
            for r in q['new_scope_review_from_frozen_witness']:
                z=r['selected_exact_locus']; x=de[z['original_line']];b=base64.b64decode(x['raw_base64'],validate=True);a=json.loads(b)
                require(sha(b)==x['raw_sha256']==z['line_sha256'] and x['source_sha256']==z['typed_dictionary_source_sha256'] and
                    (a['word'],a['pos'],a['lang_code'])==(r['dictionary_head'],r['dictionary_pos'],'de') and
                    a['senses'][z['slot']]['glosses'] in r['selected_reading'] and a.get('etymology_texts',a.get('etymology_text'))==r['literal_formation'],
                    'dictionary witness POS/reader boundary lost')
                y=r['model_anchor'];witness(y['scope'],y['sense'],m,y['membership_payload_sha256'],y['word'],y['first'])
                if j:=r['pinned_independent_lexical_locus']:
                    b=doc(j['raw_file'],j['raw_sha256']);node=html.parse(str(s/'source'/j['raw_file']))
                    head=[(t.sourceline,normal(t.text_content().replace('\xad','')).split(', ')[0]) for t in node.xpath('//main//h1')]
                    require(any(i==j['typed_article_head_line'] for i,_ in head) and
                           j['url'] in [t.get('href') for t in node.xpath('//link[@rel="canonical"]')],
                           'independent exact direct source not pinned')
            for r in q['optional_earlier_typed_role_pointers']:
                ref=r['typed_reference']
                options=[]
                for tb in ('stage643_v40_exact_family_and_discipline_roles','stage643_v41_exact_shared_primary_pivot_scopes','stage643_v42_exact_native_first_event_roles'):
                    for n,t in db.execute('select reading,payload from '+tb+' where model=? and reference=?',(m,ref)):
                        options.append((tb,n,json.loads(t)))
                require(options and any(t['language']=='de' and not t['membership_admitted'] for _,_,t in options),'no actual previous typed proof to point at')
                for j in r['active_anchor_refs']:witness(j['scope'],j['sense'],m,j['membership_payload_sha256'],f=j['first'])
            klass='new_optional_pinned_source_reading' if q['new_scope_review_from_frozen_witness'] else 'reuse_pointer_only_not_new_source'
            require(q['new_scope_review_from_frozen_witness'] or q['optional_earlier_typed_role_pointers'],'no usable non-admission proof in optional row')
            add(m,w,'external',w,'documentary-bare-link-set',q,'de',klass)
    require(rows,'no source-only witnesses')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(prev,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+T+'(model text,kind text,original_reference text,word text,reading text,payload text not null,primary key (model,kind,original_reference,word,reading)) without rowid')
            db.executemany('insert into '+T+' values(?,?,?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),optional_documentary_rows=len(rows),
                by_language=dict(Counter(q['language'] for q in rows.values())),by_status=dict(Counter(q['scope_status'] for q in rows.values())),
                no_bare_comparator_POS_assigned=True,new_global_certifications=0,rank_frequency_membership_change=False)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','prev','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();build(a.root,a.prev,a.lane,a.out)
