#!/usr/bin/env python3
"""Replay new shared-source reading proofs and exact wrong protected rank edges."""
import argparse, base64, collections, json, os, shutil, sqlite3, tempfile
from pathlib import Path
from apply_next_native_exact_formation import compound
from apply_indexed_national_morphology_clusters import CACHES, de_frozen, en_sense, read_url, same_content
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from verify_pinned_national_cache import verify_cache

BASE={'less':'9a4ae57746eb632d0ca3ca01040dbf74455125b0bceffb9645fb47377e3b75d4',
      'cond':'e317feaec99e529e1e6a632312db70a4a78b259b7c1666bc33a7543eeeec24fd'}
EN=('reviewed-english-v22-first-locus-cohorts-competitor-proof.jsonl','015875690c110d3bd19e1553fd205befabc13b2bfbcc78fc0537f30189f1efef')
DE=('de-v22-native-locked-base-cohorts-proofs.jsonl','f88bae026971ffca8e08f15d4465b20346419c67d952a35036a7837c32ca8f00')
DE2=('de-v22-native-specialist-locked-proofs.jsonl','97758ed42d25fc68b0dfeb6e703983026bb455d996cca6ac452628b4eca2ab11')
QS='f3b382e531d4b74d2161ee41b0f47058381b3f6b832c2c10fa64cf991a641a3b'
P='stage64:confirmed-membership:123788ce7b23247cfa49fb5455a7dfa66c9ca92aea627b8b68174963ceab3287'
M='stage643:model:quis:en:latin-pivot:quaestio'
TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
TABLE='stage643_v23_shared_exact_morphology_cohorts'
PRUNE='stage643_v23_exact_protected_rank_scope_pruning'
PREFIX=['post','pre','hetero']
DETERM={'Partizipialkonstruktion':('Partizipialkonstruktion','Konstruktion'),
        'Monoflexion':('Monoflexion','Flexion'),'Halbfinale':('Halbfinale','Finale'),
        'Achtelfinale':('Achtelfinale','Finale'),'Mirakelfrucht':('Mirakelfrucht','Mirakel'),
        'Elektronegativität':('Elektronegativität','negativ'),'nichtnegativ':('negativ',),
        'sensitiv':('sensitivus','sensitiv'),'Verbvalenz':('Valenz',),
        'Uniformität':('Uniformität','uniform'),'Passionsfrucht':('Passionsfrucht','Passionsblume','passio')}

def scoped_pruning(db,cache):
    raw=list(load(cache))
    require(digest(cache)==QS and len(raw)==3,'wrong questionnaire raw cache')
    base=db.execute("select b.model_id,m.sense_id,m.family,m.language,l.word,m.payload from binding b join membership m on b.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=?",(P,)).fetchone()
    require(base and tuple(base[:5])==(M,'et11:sense:9708','et11:family:quis','en','questionnaire'),'owner-approved exact historical parent changed')
    bp=json.loads(base[-1])
    require(bp['first_component_proven'] and bp['documented_first_component']=='-tio' and bp['authority']=='owner_confirmed_exact_model_review' and not bp['membership_changed'],
            'owner parent exact authority drift')
    known={}
    for rr in raw:
        s=rr['scope'];d=db.execute('select payload from direct_model_review where scope=?',(s,)).fetchone()
        q=json.loads(d[0]);a=q['source_evidence'][0]['scenario'];l=a['source_locus']
        b=base64.b64decode(rr['raw_base64'],validate=True);j=json.loads(b);w=q['word']
        require(rr['raw_sha256']==sha(b)==l[3] and rr['line']==l[2] and rr['source_sha256']==l[1],
                'exact original newline-delimited protected reading lock changed')
        pref=w.removesuffix('questionnaire')
        require(pref in PREFIX and q['protected'] and q['membership_unchanged'] and q['source_IPM_unchanged']
                and q['model_choices']==[M] and q['preferred_model']==M and a['canonical_owner_parent']==P
                and a['existing_first_component']=='-tio' and a['normalized_model_if_authorized']==M,
                'wrong protected derivational record')
        require((j['word'],j['lang_code'],j['pos'])==(w,'en','noun') and j['senses'][l[4]]['glosses']==[a['gloss']]
                and (j.get('etymology_text') or '').rsplit('\n',1)[-1]==a['formation_edge']==f'From {pref}- + questionnaire.',
                'published exact affix/reading is different')
        require(not db.execute('select 1 from binding where membership_id=?',(s,)).fetchone(),'scope unexpectedly admitted')
        known[s]=dict(word=w,scope=s,sense=q['sense'],base=P,base_sha256=sha(base[-1].encode()),cache=rr['raw_sha256'],
                      dictionary_edge=a['formation_edge'],protected_decision_sha256=sha(d[0].encode()),correct_historical_model=M)
    require(len(known)==3,'protected cohort incomplete')
    touched=[]
    models=set()
    target={'quaesta-nominalization','ad','re','in'}
    for t in TABS:
        for model,v in db.execute('select model,payload from '+t+" where model like 'stage643:model:quis:en:%' order by model").fetchall():
            if model==M: continue
            if model.rsplit(':',1)[-1] not in target:continue
            r=json.loads(v)
            w=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(model,t)).fetchone()[0]
            p=json.loads(w);old=p['recorded_competitors']
            removed=[z for z in old if z[0]=='internal' and z[1] in known]
            require(len(removed)==3 and {z[1] for z in removed}==known.keys(),'exact prior model contamination drift')
            parts=[[z[1],z[2]] for z in removed]
            require(all(r['open_internal_competitors'].count(x)==1 for x in parts),'exact legacy rank links differed')
            updated=[z for z in old if z not in removed]
            floor=p['representative_F_lower']
            remain=[z for z in updated if floor is None or z[-1]>=floor]
            rep=r['documented_representative']
            status=('documented_intervals_overlap' if not rep else 'coverage_recheck_required' if r['new_or_changed_model_competitor_coverage_requires_recheck']
                    else 'recorded_competitor_not_strictly_bounded' if remain else 'unique_in_documented_and_current_recorded_pool')
            win=rep if status=='unique_in_documented_and_current_recorded_pool' else None
            require(not (r[KEY] and r[KEY]!=win) and not p['coverage_complete'] and not p['global_certified'],'rank regression or wrong certification')
            rp=r|{'open_internal_competitors':[x for x in r['open_internal_competitors'] if x not in parts],KEY:win,'current_recorded_pool_status':status}
            pp=p|{'recorded_competitors':updated,'unbounded_or_overlapping_recorded_competitors':remain,
                  'strict_recorded_representative':win,'status':status}
            journal=dict(model=model,rank_table=t,original_rank_sha256=sha(v.encode()),original_pool_sha256=sha(w.encode()),
                         exact_removed_edges=removed,proof=[known[z[1]] for z in removed],prior_status=p['status'],new_status=status,
                         new_strict_recorded_representative=win if win!=r[KEY] else None,original_hold_and_correct_model_untouched=True)
            touched.append((t,model,rp,pp,journal))
            models.add(model)
    require(len(touched)==8 and len(models)==4,'unscoped or missing exact rank changes')
    return touched

def loadproof(h,l):
    f=h/'first-cycle'; c=h/'sealed-source-cache'
    def read(v):
        p=f/v[0];require(digest(p)==v[1],'exact reviewed cluster changed');return list(load(p))
    en=[q for q in read(EN) if l in q['base_attested_same_sense']];de=read(DE)+read(DE2)
    for r in en:r['base']={'word':r['base_attested_same_sense'][l]['base_word']}
    def mach(d,e):
        h=en_sense(d,e)
        return h is not None and not h.get('alt_of') and not h.get('form_of') and (d.get('etymology_text') or '').rsplit('\n',1)[-1]==e['national_edge']
    verify_cache(c/'en-physical-rows.jsonl.gz',CACHES['en'],en,'en',mach)
    raw={x['line']:x for x in load(c/'en-physical-rows.jsonl.gz')}
    ok=collections.Counter();hold=[]; ee=[]
    for e in en:
        d=json.loads(base64.b64decode(raw[e['source']['line']]['raw_base64'],validate=True))
        # Standard Wiktextract 'etymon' and 'ety' trees encode the same literal :af event.
        # Canonicalize only v['name'], never args, sources, or reading.
        before=e['published_template_local_analysis']
        originals=d.get('etymology_templates',[])
        e['published_template_local_analysis']=[v|{'name':'ety'} if v['name']=='etymon' else v for v in before]
        d['etymology_templates']=[v|{'name':'ety'} if v['name']=='etymon' else v for v in originals]
        verified=compound(d,e)
        e['published_template_local_analysis']=before
        if not verified:
            hold.append(dict(word=e['word'],sense=e['dictionary_sense'],reason='no independently matched explicit compound template + literal base'))
            continue
        ee.append(e)
    require(digest(c/'de-physical-rows.jsonl.gz')==CACHES['de'],'German sealed cache drift')
    cd={x['line']:x for x in load(c/'de-physical-rows.jsonl.gz')}
    return ee,de,cd,hold

def replay(home,lane,out,exclude):
    h=home/'national';p=h/'live-v22'/f'{lane}.sqlite'
    require(not out.exists() and digest(p)==BASE[lane],'base or output changed')
    en,de,cd,held=loadproof(h,lane)
    oldq=home/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'
    originals={(x['model'],x['reference'],sha(canon(x).encode())) for x in load(oldq) if x['kind']=='external'}
    deny={(r['family'],r['language'],r['word'].casefold()) for f in exclude for r in load(f)}
    sources={}; proof={}
    def add(m,ref,key,q,kind):
        k=(m,ref,key);require(k not in proof,'duplicate exact evidence')
        proof[k]=q|dict(classification=kind,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True)
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        touched=scoped_pruning(db,h/'sealed-source-cache/en-v23-questionnaires-physical-rows.jsonl.gz')
        def check(m,ref,l):
            z=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
            n=l.get('rank_ordinal',l.get('source_rank_ordinal'));r=l.get('row',l.get('source_rank_record'))
            require(sha(z.encode())==l['pool_sha256'] and json.loads(z)['recorded_competitors'][n]==r and
                    r[:2]==['external',ref],'exact current pool row drift')
        for q in en:
            if (q['family'],'en',q['word'].casefold()) in deny:continue
            for l in q['exact_competitor_links']:
                if l['projection']!=lane:continue
                m,ref=l['model'],l['reference']
                require(ref==q['word']+'\t'+q['pos'] and m==q['target_model'],'native exact role mismatch')
                check(m,ref,l)
                b=q['base_attested_same_sense'][lane]
                x=db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                                on b.membership_id=m.id where m.id=?''',(b['scope'],)).fetchone()
                require(x and x[:2]==(b['sense'],m) and sha(x[2].encode())==b['base_hash'],'unchanged exact base not joined')
                require(json.loads(x[2])['gloss']==b['base_gloss'],'attested same-base meaning mismatch')
                add(m,ref,q['dictionary_sense'],q,'same_first_event_routed_through_exact_compound_base')
        for q in de:
            if q['lane']!=lane or (q['family'],'de',q['word'].casefold()) in deny:continue
            m,ref=q['model'],q['exact_typed_reference']
            require(ref==q['word']+'\t'+q['pos'] and (m,ref,q['worklist_digest']) in originals,'legacy exact typed scope missing')
            for x in q['pool_locks']:check(m,ref,x|{'pool_sha256':q['pool_sha256']})
            r=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()[0]
            require(sha(r.encode())==q['confirmed_current_rank_record_sha256'],'German model link differs')
            frozen=de_frozen(cd,q);require(frozen,'frozen native reading absent')
            witnesses=[]
            for u in q['shared_base_sources']:
                if u not in sources:sources[u]=read_url(h/'v23-proof',u)
                item=sources[u]
                if item and any(same_content(item[1],t) for t in DETERM[q['word']]):
                    witnesses.append(dict(url=u,source_sha256=item[0]))
            if not witnesses:
                held.append(dict(word=q['word'],model=m,reason='missing corroborating primary body'));continue
            add(m,ref,'de-scoped-native:'+q['word'],q|dict(primary_source_proofs=witnesses,frozen_proofs=frozen),
                'native_structural_formation_limited_to_exact_reading')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(proof[k])) for k in sorted(proof)])
            db.execute('create table '+PRUNE+'(rank_table text,model text,payload text not null,primary key(rank_table,model)) without rowid')
            for t,m,rp,pp,j in touched:
                db.execute('update '+t+' set payload=? where model=?',(canon(rp),m))
                db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(pp),m,t))
                db.execute('insert into '+PRUNE+' values(?,?,?)',(t,m,canon(j)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(proof),
                proof_counts=dict(collections.Counter(v['language'] for v in proof.values())),unresolved=held,
                exact_rank_comparisons_removed=sum(len(j['exact_removed_edges']) for *_,j in touched),
                new_recorded_rank_leaders=[j for *_,j in touched if j['new_strict_recorded_representative']],
                sources={u:j[0] for u,j in sorted(sources.items()) if j},membership_or_frequency_changes=0,global_changes=0)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);p.add_argument('--exclusions',type=Path,nargs='+',required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out,a.exclusions)
