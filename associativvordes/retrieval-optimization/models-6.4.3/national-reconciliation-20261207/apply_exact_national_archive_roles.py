#!/usr/bin/env python3
"""Verify frozen dictionary readings and preserve exact positive archival competitor roles."""
import argparse,base64,collections,json,math,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from apply_next_shared_en_de_cohorts import en_source
from apply_indexed_national_morphology_clusters import CACHES
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from verify_pinned_national_cache import verify_cache

BASE={'less':'580b7931a1f1959a92306f409c73e997f9549b196d13134e6a4d37925be243a9',
      'cond':'ac10b74e6456b14f94633d63101356c16410f3d7f7c8d1e07a66bb8b78350a88'}
TABLE='stage643_v26_exact_national_morphology_roles'
RANKS=('stage643_model_rank','stage643_working_rank')
M='stage643:model:carn:en:latin-pivot:carnivorus'
PIN='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
EN=('reviewed-english-v25-first-locus-cohorts-competitor-proof.jsonl','ea1f2788374bac0048a0777791e7722e39375bed87d1ba8c5ef4d0a269b52291')
ARC=('en-v25-carnivorus-prior-archive-positive-proof.jsonl','01d936ba93296011271b21540bc2df191949ff650868d7814cc795f270f9a1a8')
def replay(home,lane,out):
    h=home/'national'; p=h/'live-v25'/f'{lane}.sqlite'; a=home/'et11.zip'
    require(not out.exists() and digest(p)==BASE[lane] and digest(a)==PIN,'pinned checkpoint drift')
    inp=h/'v26-proof'; c=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
    def packet(spec):
        path=inp/spec[0]; require(digest(path)==spec[1],'proof packet drift'); return list(load(path))
    en=[a for a in packet(EN) if lane in a['base_attested_same_sense']]
    arc=packet(ARC)
    verify_cache(c,CACHES['en'],en,'en',lambda d,r:en_source(d,r,lane))
    raw={x['line']:x for x in load(c)}
    def physical(src):
        rr=raw[src['line']]; v=base64.b64decode(rr['raw_base64'],validate=True)
        require(sha(v)==src['raw_sha256']==rr['raw_sha256'] and
                rr['source_sha256']==src['sha256'],'exact physical source line drift')
        return json.loads(v)
    def archived_entries():
        ids={x[k] for x in arc for k in ('scope','sense_id','lexeme_id')}
        with zipfile.ZipFile(a) as z:
            return {v['id']:(v,sha(b)) for t in ('lexemes','senses','memberships') for b in z.open(f'database/{t}.jsonl')
                    if (v:=json.loads(b))['id'] in ids}
    rows={}; edits=[]; arch=archived_entries()
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def pool(model,table='stage643_model_rank'):
            q=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table=?",(model,table)).fetchone()
            require(q,'rank context absent')
            return q[0],json.loads(q[0])
        def witness(scope):
            return db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                                on b.membership_id=m.id where m.id=?''',(scope,)).fetchone()
        def add(model,ref,word,reading,payload,kind):
            key=model,ref,reading
            require(key not in rows,'ambiguous or duplicate evidence scope')
            rows[key]=payload|dict(word=word,language='en',classification=kind,membership_admitted=False,
                                   frequency_changed=False,rank_mutated=False,other_readings_remain_open=True)
        for q in en:
            m=q['target_model']; w=q['word']; b=q['base_attested_same_sense'][lane]
            v=witness(b['scope'])
            require(v and v[:2]==(b['sense'],m) and sha(v[2].encode())==b['base_hash']
                    and json.loads(v[2])['gloss']==b['base_gloss'],'active source base drift')
            require(not db.execute("select 1 from direct_model_review where json_extract(payload,'$.family')=? and json_extract(payload,'$.language')='en' and json_extract(payload,'$.word')=? and json_extract(payload,'$.protected')=1",(q['family'],w)).fetchone(),
                    'protected residual overlaps source-only cohort')
            for l in q['exact_competitor_links']:
                if l['projection']!=lane: continue
                ps,p0=pool(m); ref=l['reference']
                require(ref==w+'\t'+q['pos'] and l['model']==m and sha(ps.encode())==l['pool_sha256']
                        and p0['recorded_competitors'][l['rank_ordinal']]==l['row']
                        and l['row'][:2]==['external',ref],'exact competitor link drift')
                add(m,ref,w,q['dictionary_sense'],q,'same_first_event_routed_through_confirmed_native_base')
        for q in arc:
            scope,sense,lex=q['scope'],q['sense_id'],q['lexeme_id']
            (l,ls),(s,ss),(mem,ms)=[arch[x] for x in (lex,sense,scope)]
            require(q['archive_sha256']==PIN and q['archive_entry_raw_shas']==[ls,ss,ms] and
                    mem['source_status']=='confirmed' and mem['status']=='working_included' and
                    mem['lexeme_id']==s['lexeme_id']==lex and mem['sense_id']==sense and
                    mem['family_id']=='et11:family:carn' and s['gloss']==q['archive_gloss']
                    and q['target_model']==M and l['language']=='en','archived input identity drift')
            for d in q['dictionary_path']:
                z=physical(d['source']); o=z['senses'][d['slot']]
                t=d['template']
                require((z['word'],z['lang_code'],z['pos'],o['id'],o['glosses'])==(d['word'],'en',d['pos'],d['sense'],d['gloss'])
                        and not o.get('alt_of') and not o.get('form_of') and any(v['name']==t['template'] and
                        all(v['args'].get(k)==val for k,val in t['args'].items()) for v in z['etymology_templates']),
                        'archival source reading or route is not exact')
            x=q['dictionary_path'][-1]; w=x['word']
            require(w==l['original_spelling'] and x['pos']==l['pos'] and
                    not db.execute('select 1 from membership where id=?',(scope,)).fetchone() and
                    not db.execute('select 1 from stage643_owner_scope_reapplication where id=?',(scope,)).fetchone(),
                    'running membership changed since archived exact join')
            k=q['rank_context'][lane]; ps,pp=pool(M); v=witness(k['witness_scope'])
            require(sha(ps.encode())==k['pool_sha256'] and pp['recorded_competitors'][k['rank_ordinal']]==k['row'] and
                    k['row'][:2]==['prior:archive_open',scope] and v[1]==M and sha(v[2].encode())==k['witness_payload_sha256']
                    and json.loads(v[2])['documented_first_component']==q['first_component'],'archived rank match drift')
            for tb in RANKS:
                _,st=pool(M,tb)
                require(sum(z==k['row'] for z in st['recorded_competitors'])==1 and not st['global_certified'] and
                        k['row'][3]>=st['representative_F_lower'],'archived scope is not a live challenger')
            f=db.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(lex,)).fetchone()
            require(f and f[0]==0 and f[1]<=k['row'][3],'recorded archival F interval drift')
            rec=json.loads(f[2]); cap_proof=None
            require(rec['F']==list(f[:2]) and not rec['sense_IPM_certified'],'sense IPM must not be inferred')
            if f[1]<k['row'][3]:
                require(lane=='cond' and scope=='et11:membership:13087','unapproved conditional source transfer')
                sources=db.execute("select payload from stage643_efficient_lemma_cap where json_extract(payload,'$.lexeme')=?",(lex,)).fetchall()
                require(len(sources)==1,'missing exact typed spelling cap')
                s0=sources[0][0]; cap=json.loads(s0); u=cap['source']
                require(cap['word']==w and cap['IPM']==[0,0.056359]==rec['IPM'][u] and not cap['sense_IPM_certified'] and
                        cap['raw_envelope']['normalization_key']==w and cap['raw_envelope']['approved_sha256']=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b',
                        'scoped conditional lemma cap drift')
                score=lambda x:100 if x is None else min(100,100*math.log1p(x)/math.log(301))
                upper=sum(score(v['mean_IPM'][1])*v['weight'] for v in rec['categories'].values())
                require(abs(upper-f[1])<1e-12,'cached conditional F formula differs')
                cap_proof=sha(s0.encode())
                for tb in RANKS:
                    ptxt,state=pool(M,tb)
                    rtxt=db.execute('select payload from '+tb+' where model=?',(M,)).fetchone()[0]
                    rr=json.loads(rtxt)
                    old=k['row']; new=[*old[:3],f[1]]
                    require(f[1]>=state['representative_F_lower'] and
                            rr['open_prior_competitors'].count(['archive_open',scope,old[3]])==1,
                            'cap would change rank status without adjudication')
                    for key in ('recorded_competitors','unbounded_or_overlapping_recorded_competitors'):
                        require(state[key].count(old)==1,'prior exact competitor occurrence drift')
                        state[key]=[new if z==old else z for z in state[key]]
                    rr['open_prior_competitors']=[['archive_open',scope,f[1]] if z==['archive_open',scope,old[3]] else z for z in rr['open_prior_competitors']]
                    edits.append((tb,rr,state))

            add(M,scope,w,sense,q|dict(family=mem['family_id'],pos=x['pos'],word_reference=w+'\t'+x['pos'],
                 F=list(f[:2]),previous_recorded_upper=k['row'][3],conditional_lemma_cap_proof_sha256=cap_proof,ipm_observations_sha256=sha(f[2].encode()),numeric_comparison_still_open=True,
                 independent_admission_required=True),'genuine_same_model_archived_competitor_no_development_promotion')
    require(sum(k[1].startswith('et11:membership:') for k in rows)==2,'missing genuine archival competitor')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite'; shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(rows[k])) for k in sorted(rows)])
            for tb,rr,st in edits:
                db.execute('update '+tb+' set payload=? where model=?',(canon(rr),M))
                db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(st),tb,M))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(rows),
                counts=dict(collections.Counter(v['classification'] for v in rows.values())),
                rank_bounds_tightened=len(edits),no_source_IPM_or_membership_change=True,development_partition_unchanged=True)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out)
