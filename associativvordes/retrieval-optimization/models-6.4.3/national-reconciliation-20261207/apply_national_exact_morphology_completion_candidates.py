#!/usr/bin/env python3
"""Replay scoped native base links, definitive archive-sourced formative identity, and holds."""
import argparse,base64,json,os,shutil,sqlite3,tempfile
from pathlib import Path
from apply_indexed_national_morphology_clusters import CACHES
from integrate_national_competitor_evidence import load
from attach_v12_documentary_evidence import Parse,sha
from reconcile_national_formation import canon,digest,require

BASE={'less':'6148eba3e1f8f045ae68fbd0f320d7dfc99015d03738e1d8140316f0c1b4689a',
      'cond':'529c0755a24307aa4c528de307d103f43033dbecb279d4a689485928faf1a742'}
TABLE='stage643_v33_exact_national_native_scoped_population'
EN=('en-scope-reviewed-native-exact-cohorts.jsonl','e835f874a94ab5c9d7d1ad9ba49c2718e60120775733fb6ec019789d1111a9fe')
PARENTS=('en-world-documentary-parents.jsonl.gz','739fd6599b95b34ef1b891a341d1e07a6177625f254902925c414614e35c28f2')
DE=('de-current-sole-scoped-positive-and-limits.jsonl','3ba89ca3b366d44f9edd12fad81e863d7ca3594601a5d2086ec2f16e48a9d6da')
RU='stage643:model:fac:ru:latin-pivot:factum-nominalization'
def replay(home,lane,out):
    h=home/'national'; p=h/'live-v32'/f'{lane}.sqlite'; s=h/'v33-proof'
    require(not out.exists() and digest(p)==BASE[lane],'output or baseline drift')
    def lock(v):
        f=s/v[0];require(digest(f)==v[1],'proof packet changed');return f
    def raw(lang,checksum):
        f=h/'sealed-source-cache'/f'{lang}-physical-rows.jsonl.gz'
        require(digest(f)==checksum,'unaltered native edition cache required')
        return {r['line']:r for r in load(f)}
    en=raw('en',CACHES['en']); de=raw('de',CACHES['de'])
    ru=raw('ru','338dcc165c99e03493a66ca6a1ce6dc8f36b077ae3a8344de086067b26400d61')
    pm={r['line']:r for r in load(lock(PARENTS))}
    def read(raw,line,pin):
        rr=raw[line];b=base64.b64decode(rr['raw_base64'],validate=True)
        require(sha(b)==rr['raw_sha256']==pin,'physical raw reading provenance changed')
        return json.loads(b)
    def txt(path,pin,*words):
        b=path.read_bytes();require(sha(b)==pin,'primary exact source changed')
        q=Parse();q.feed(b.decode(errors='replace'));t=' '.join(' '.join(q.body).split())
        require(all(w in t for w in words),'literal exact dictionary passage changed')
    f=s/'ru-factit'
    r_sources=(
       ('factit-wiki.html','e695d8e88b2538bc244206dba3939e93f3c84d1551cc36ab5ab0e99550cbaefa','https://ru.wiktionary.org/w/index.php?title=фактить&oldid=14455751',('говорить правду','Происходит от существительного','factum','Моран')),
       ('factum-acad.html','aacc34b93d8ee8a5c8ad592cc2d1dbc62162743df76dfdae4f10858557d82d12','https://www.dictionnaire-academie.fr/article/A9F0062',('participe passé neutre substantivé','factum','facere')),
       ('fact-fasmer.html','f42a2840cd2ccd0d9820f132dbbdc2934c26f4950912da376aa187299e2410f4','https://lexicography.online/etymology/vasmer/ф/факт',('польск. fakt','factum')))
    for name,pin,_,terms in r_sources:txt(f/name,pin,*terms)
    hist='4dec8626eb1acaf9712c41212cf2368d34969690f2537fd56e51dc8bf4e13295'
    require(digest(f/'fact-veselitsky.pdf')==hist and digest(f/'veselitsky-page6-ocr.txt')=='05f34a111a1a1ba85014bf39d64dd56f31b3a3a82746cc9b5a15caef39c0a9ba'
            and 'factum' in (f/'veselitsky-page6-ocr.txt').read_text(),'original published historical archive or page view altered')
    o={}; all_language={}
    def add(model,ref,reading,q,kind):
        key=model,ref,reading
        require(key not in o,'duplicate exact evidence')
        o[key]=q|dict(classification=kind,membership_admitted=False,frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
        all_language[q['language']]=all_language.get(q['language'],0)+1
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def pool(model):
            p=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(model,)).fetchone()[0]
            return p,json.loads(p)
        def witness(scope):
            return db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                                on b.membership_id=m.id where m.id=?''',(scope,)).fetchone()
        for q in load(lock(EN)):
            if q['lane']!=lane:continue
            w,m,ref=q['word'],q['root_model'],q['reference']
            require(ref==w+'\t'+q['pos'],'typed comparison scope lost')
            rr=q['source']; d=read(en,rr['line'],rr['raw_sha256']); r=[x for x in d['senses'] if x.get('id')==q['source_dictionary_sense']]
            require(len(r)==1 and (d['word'],d['pos'],d['lang_code'],r[0]['glosses'])==(w,q['pos'],'en',q['source_dictionary_gloss'])
                    and not r[0].get('form_of') and not r[0].get('alt_of')
                    and d['etymology_text']==q['source_literal_etymology'] and q['source_typed_template'] in d['etymology_templates'],
                    'source scope or native etymology drift')
            for pp in q['parent_dictionary_readings']:
                j=read(pm,pp['line'],pp['raw_sha256'])
                require((j['word'],j['lang_code'],j['pos'])==(q['typed_native_base'],'en',q['typed_native_base_pos'])
                        and any(x.get('id')==pp['id'] and x.get('glosses')==pp['glosses'] for x in j['senses']),'native parent witness changed')
            require(q['parent_dictionary_readings'],'new source had no real parent witness')
            for pp in q['live_exact_priors']:
                x=witness(pp['scope'])
                require(x and x[:2]==(pp['sense'],m) and sha(x[2].encode())==pp['membership_payload_sha256']
                       and json.loads(x[2])['documented_first_component']==pp['first'],'source parent has become inactive')
            ps,st=pool(m); locks=[(i,x) for i,x in enumerate(st['recorded_competitors']) if x[:2]==['external',ref]]
            require(len(locks)==1,'native exact candidate scope lost')
            add(m,ref,q['source_dictionary_sense'],q|dict(current_pool_sha256=sha(ps.encode()),current_pool_role=locks[0]),
                'historically_consistent_exact_native_scope_from_verified_active_parent')
        for q in load(lock(DE)):
            if q['lane']!=lane:continue
            w,m,ref=q['word'],q['model'],q['exact_typed_reference']; ps,st=pool(m)
            rp=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()[0]
            require(ref==w+'\t'+q['pos'] and sha(ps.encode())==q['pool_sha256'] and sha(rp.encode())==q['confirmed_current_rank_record_sha256'],
                    'old German exact ranked head drift')
            for a in q['pool_locks']:
                require(st['recorded_competitors'][a['source_rank_ordinal']]==a['source_rank_record']
                        and a['source_rank_record'][:2]==['external',ref],'German evidence applied to a different word/POS')
            for a in q['active_exact_first_formative_anchors']:
                x=witness(a['scope'])
                require(x and x[:2]==(a['sense'],m) and sha(x[2].encode())==a['membership_payload_sha256'],'German native base identity drift')
            for a in q['sources']:
                require(digest(s/'de-raw'/a['raw_cache_filename'])==a['raw_sha256'],'German source receipt invalid')
            for a in q['frozen_exact_heads']:
                if a['physical'] in de:
                    raw_de=read(de,a['physical'],a['raw_sha']);require(raw_de['word']==w and raw_de['pos']==q['pos'],'German source typed identity altered')
                else:
                    loc=s/'de-raw'/('frozen-de-'+str(a['physical'])+'.raw')
                    require(digest(loc)==a['raw_sha'] and json.loads(loc.read_bytes())['word']==w,'frozen exact auxiliary source drift')
            in_scope=q['status']; freq_note=None
            if w=='auditieren':
                pri=db.execute("select payload from stage643_original_cap_model_disposition where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
                u=json.loads(pri)
                e,=[z for z in u['external_blocker_source_intervals'] if z['candidate']==ref]
                require(all(v[0]==0 for v in e['nonpoint_sources'].values()) and
                        st['recorded_competitors']==[['external',ref,67.81056888371742,e['F_upper']]],
                        'historical upper bound must not be interpreted as measured lower')
                freq_note=dict(current_conservative_F_interval=[0,e['F_upper']],old_upper=67.81056888371742,
                               previous_interval_evidence_sha256=sha(pri.encode()),does_not_prove_dominance=True)
            add(m,ref,'de-scope:'+w,q|dict(verified_numeric_limit_note=freq_note),
                'verified_exact_national_competitor_first_formative' if in_scope=='exact_true_rank_role' else 'documentary_role_hold:'+in_scope)
        extra=('de-exact-three-additional-native-proof.jsonl','dd94ba109c0bd050436e4325f73a6032946d9210ace1fb034856f79eb78f542c')
        add_de={}
        for q in load(lock(extra)):
            if q['lane']!=lane:continue
            t,w,m=q['rank_table'],q['word'],q['model']
            require(t in ('stage643_model_rank','stage643_working_rank'),'inexact target table')
            ref=w+'\t'+q['pos']; ps=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table=?",(m,t)).fetchone()[0]
            rr=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0];st=json.loads(ps)
            require(sha(ps.encode())==q['pool_sha256'] and sha(rr.encode())==q['confirmed_current_rank_record_sha256']
                    and st['representative_F_lower']==q['representative_F_lower'],'exact additional German row changed')
            for l in q['pool_locks']:
                require(st['recorded_competitors'][l['source_rank_ordinal']]==l['source_rank_record']
                        and l['source_rank_record'][:2]==['external',ref],'typed additional comparison changed')
            for a in q['active_exact_prior_anchors']:
                x=witness(a['scope'])
                require(x and x[:2]==(a['sense'],m) and sha(x[2].encode())==a['membership_payload_sha256'],'German exact ancestor no longer active')
            for a in q['sources']:
                require(digest(s/'de-raw'/a['raw_cache_filename'])==a['raw_sha256'],'German supplemental exact documentary original changed')
            add_de.setdefault((m,ref,w),[]).append(q)
        require(len(add_de)==3,'additional German exact typed targets incomplete')
        for (m,ref,w),ls in sorted(add_de.items()):
            require({r['rank_table'] for r in ls}=={'stage643_model_rank','stage643_working_rank'},'one typed rank projection omitted')
            add(m,ref,'de-specialist:'+w,ls[0]|dict(language='de',family='et11:family:'+m.split(':')[2],verified_both_rank_table_scopes=ls),
                'verified_exact_national_competitor_first_formative')
        # Exact Russian text proves a formation path, not admission. Preserve
        # lower uncertainty, other roles and all original frequency rows.
        j=read(ru,441211,'2d79932d7b19866f2f8a0d217c65d51c8b21a91cd3ed47932224a7f00d089d93')
        require(j['word']=='фактить' and j['pos']=='verb' and len(j['senses'])==1 and
                j['etymology_text'].startswith('From факт') and 'to tell the truth' in j['senses'][0]['glosses'][0],
                'precise frozen Russian head or reading changed')
        ws=witness('et11:membership:1390')
        require(ws and ws[:2]==('et11:sense:1390',RU) and
                json.loads(ws[2])['documented_first_component']=='factum_nominalization','active noun source changed')
        ps,st=pool(RU); got=[(i,e) for i,e in enumerate(st['recorded_competitors']) if e[:2]==['external','фактить\tverb']]
        require(len(got)==1 and 'фактить' in {e[1] for e in st['recorded_competitors'] if e[0]=='external'},'exact vs untyped Russian identity lost')
        add(RU,'фактить\tverb',j['senses'][0].get('id') or 'ru-factit-exact-verb',dict(word='фактить',pos='verb',language='ru',family='et11:family:fac',
                published_linguistic_analysis=dict(url='https://ruslang.ru/doc/etymology/1965b/07-veselitskij.pdf#page=6',pdf_file_page=6,printed_page=181,raw_sha256=hist),
                exact_articles=[dict(url=u,sha256=pin) for _,pin,u,_ in r_sources],
                loan_routes={'polish_intermediary':'Latin factum → Polish fakt → Russian факт','direct':'Latin factum → Russian факт'},
                common_prior_formative='factum_nominalization',current_exact_verb_source_line=441211,
                source_prerequisite_scope='et11:membership:1390',base_payload_sha256=sha(ws[2].encode()),current_pool_sha256=sha(ps.encode()),typed_comparison=got[0],
                untyped_and_anonymous_records_remain_separate=True,no_new_lexical_point=True),
            'exact_modern_verb_same_earlier_nominalization_both_loan_routes')
    require(all_language=={'en':23 if lane=='less' else 18,'de':20,'ru':1},'unexpected applied by-language evidence count')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(o[k])) for k in sorted(o)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(o),by_language=all_language,
                no_frequency_rank_membership_change=True,development_partition_unchanged=True,global_certifications=0)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out)
