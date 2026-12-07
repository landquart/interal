#!/usr/bin/env python3
"""Replay scoped active-base EN compounds and original German technical evidence."""
import argparse,base64,collections,json,os,re,shutil,sqlite3,tempfile
from pathlib import Path
from apply_next_native_exact_formation import compound
from apply_indexed_national_morphology_clusters import CACHES,en_sense,read_url,same_content
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from verify_pinned_national_cache import verify_cache

BASE={'less':'2c941ac19fbc8ea7573e3225139d421fee9c0b93fc6abe296dc8418f6870e548',
      'cond':'8d6591fa8f3fd9e0f8cb40ac1d9a82844d971e526e858b4386f39a950512f1dc'}
EN=('reviewed-english-v23-first-locus-cohorts-competitor-proof.jsonl','c1c023c358495fb976fb7bf7f6df6961ae4cdc067ffc6cf68e35b5381e51d1ab')
DE=('de-v22-wiedemann-lumin-exact-historical.jsonl','191df98683df42beb716e12f4991578708bdec7ed6c900d635941336e0b0fb86')
TABLE='stage643_v25_shared_native_and_historical_technical_cohorts'
ORIGINAL={'1888.txt':'ddc277fe4a2e21942b42aa49f516c8edc3eb419d389b6cd9a4bbf83c9ac75d8e',
          'page447.jpg':'f73207c5ea3f136c981026f778410c334a3dd74842c57737e8cadf3b6a04ce51',
          'page448.jpg':'9053f4a3c05d10c9a6cd5a6c7f9fe0e8140cf0c903d54d403c690b6fa3fa2fe7'}
def en_source(d,e,lane):
    h=en_sense(d,e)
    if h is None or h.get('alt_of') or h.get('form_of'):return False
    if (d.get('etymology_text') or '').rsplit('\n',1)[-1]!=e['national_edge']:return False
    v=e|{'base':{'word':e['base_attested_same_sense'][lane]['base_word']}}
    elem=[x|{'name':'ety'} if x['name']=='etymon' else x for x in e['published_template_local_analysis']]
    d=d|{'etymology_templates':[x|{'name':'ety'} if x['name']=='etymon' else x for x in d.get('etymology_templates',[])]}
    return compound(d,v|{'published_template_local_analysis':elem})

def historical_lumin(h,q,full,src):
    page=q['source']['published_page']; form=q['historical_exact_printed_form']
    require(page in (447,448) and q['source']['scan_image_sha256']==ORIGINAL[f'page{page}.jpg'] and
            q['source']['local_verified_ocr_sha256']==ORIGINAL['1888.txt'] and q['source']['doi']=='10.1002/andp.18882700703'
            and q['assume_prior_latin_verb'] is False and q['retain_duden_donor_variant'],
            'historical source/model safeguards changed')
    rng=full[47988:48052]
    block=' '.join(re.sub(r'-\s*\n\s*','', '\n'.join(rng)).split())
    require('Namen Luminescenz' in block and 'luminescirende' in block,'actual naming proposal not found')
    if form=='Triboluminescenz':
        require('Leuchten Tribo-' in block and 'luminescenz heissen' in block,'elliptical naming assertion not found')
    else:
        require(form in block,'exact historical German term missing')
    exact=[]
    for u in q['additional_exact_source_locators']:
        if u not in src:src[u]=read_url(h/'v25-proof',u)
        j=src[u]
        if j and same_content(j[1],q['word']):exact.append(dict(url=u,source_sha256=j[0]))
    if q['additional_exact_source_locators'] and not exact:return None
    return dict(ocr_sha256=ORIGINAL['1888.txt'],image_sha256=ORIGINAL[f'page{page}.jpg'],printed_page=page,
                ocr_line_interval=[47989,48052],scope_form=form,printed_in_ellipsis=(form=='Triboluminescenz'),
                direct_modern_primary=exact,no_claim_of_exclusive_modern_donor=True,prior_latin_verb_not_inferred=True)

def replay(home,lane,out,exclude):
    h=home/'national';p=h/'live-v24'/f'{lane}.sqlite';f=h/'first-cycle';c=h/'sealed-source-cache'
    require(not out.exists() and digest(p)==BASE[lane],'base or output changed')
    def inp(spec):
        path=f/spec[0];require(digest(path)==spec[1],'exact reviewed cluster changed');return list(load(path))
    en=[a for a in inp(EN) if lane in a['base_attested_same_sense']];de=inp(DE)
    for name,pin in ORIGINAL.items():require(digest(h/'v25-proof/wiedemann'/name)==pin,'primary Wiedemann proof changed')
    full=(h/'v25-proof/wiedemann/1888.txt').read_text(errors='replace').splitlines()
    raw={x['line']:x for x in load(c/'en-physical-rows.jsonl.gz')}
    def literal(d,e):
        ss=en_sense(d,e)
        return ss is not None and (d.get('etymology_text') or '').rsplit('\n',1)[-1]==e['national_edge']
    verify_cache(c/'en-physical-rows.jsonl.gz',CACHES['en'],en,'en',literal)
    bcp=c/'de-physical-rows.jsonl.gz'
    require(digest(bcp)==CACHES['de'],'German base cache changed')
    de_raw={r['line']:r for r in load(bcp)}
    src={};hold=[];works={}
    no={(x['family'],x['language'],x['word'].casefold()) for path in exclude for x in load(path)}
    orig={(x['model'],x['reference'],sha(canon(x).encode())) for x in load(home/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz') if x['kind']=='external'}
    def add(key,q,kind):
        require(key not in works,'duplicate exact comparison scope')
        works[key]=q|dict(classification=kind,frequency_changed=False,membership_admitted=False,rank_mutated=False,other_readings_remain_open=True)
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def eq(model,ref,pin,ordinal,edge):
            rs=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(model,)).fetchone()
            require(rs and sha(rs[0].encode())==pin and json.loads(rs[0])['recorded_competitors'][ordinal]==edge and
                    edge[:2]==['external',ref],'exact live scoped pool link drift')
        for q in en:
            if (q['family'],'en',q['word'].casefold()) in no:continue
            d=json.loads(base64.b64decode(raw[q['source']['line']]['raw_base64'],validate=True))
            if not en_source(d,q,lane):
                hold.append(dict(word=q['word'],sense=q['dictionary_sense'],reason='no validated explicit literal same-base template'));continue
            for l in q['exact_competitor_links']:
                if l['projection']!=lane:continue
                m,ref=l['model'],l['reference']
                require(ref==q['word']+'\t'+q['pos'] and m==q['target_model'],'native exact role mismatch')
                eq(m,ref,l['pool_sha256'],l['rank_ordinal'],l['row'])
                b=q['base_attested_same_sense'][lane]
                x=db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                                on b.membership_id=m.id where m.id=?''',(b['scope'],)).fetchone()
                require(x and x[:2]==(b['sense'],m) and sha(x[2].encode())==b['base_hash'] and
                        json.loads(x[2])['gloss']==b['base_gloss'],'exact same-sense active base absent')
                add((m,ref,q['dictionary_sense']),q,'same_first_event_routed_through_confirmed_native_base')
        for q in de:
            if q['lane']!=lane or (q['family'],'de',q['word'].casefold()) in no:continue
            m,ref=q['model'],q['reference']
            require(ref==q['word']+'\t'+q['pos'] and (m,ref,q['record_sha256']) in orig,'exact original technical comparison not joined')
            for ll in q['pool_locks']:eq(m,ref,q['pool_sha256'],ll['source_rank_ordinal'],ll['source_rank_record'])
            pr=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()[0]
            require(sha(pr.encode())==q['confirmed_current_rank_record_sha256'],'technical scope rank altered')
            prior=q.get('frozen_head')
            if prior:
                loc,rawsha,_=prior
                x=de_raw[loc];b=base64.b64decode(x['raw_base64'],validate=True);j=json.loads(b)
                require(sha(b)==rawsha==x['raw_sha256'] and (j['word'],j['lang_code'],j['pos'])==(q['word'],'de',q['pos']),
                        'frozen verb source word/POS drift')
            proof=historical_lumin(h,q,full,src)
            if proof is None:
                hold.append(dict(word=q['word'],model=m,reason='missing modern corroborating source body'));continue
            kind=('original_historical_term_not_exclusive_modern_donor' if q['evidence_status']=='historical_attestation_only' else
                  'shared_scoped_historical_technical_base_nonexclusive')
            add((m,ref,'de-historical-scope:'+q['word']),q|dict(verified_original_source_proof=proof),kind)
    require(works,'no scoped evidence')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(works[k])) for k in sorted(works)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(works),unresolved=hold,
                counts=dict(collections.Counter(v['language'] for v in works.values())),
                sources={u:j[0] for u,j in sorted(src.items()) if j},no_rank_frequency_membership_change=True)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);p.add_argument('--exclusions',type=Path,nargs='+',required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out,a.exclusions)
