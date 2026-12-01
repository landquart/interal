#!/usr/bin/env python3
"""Full-scale task census. Source evidence never auto-promotes canonical membership."""
import collections, hashlib, json, os, resource, sqlite3, time
from pathlib import Path
R=Path(__file__).resolve().parent; O=R/'result'
POLICY='owner-2026-12-02-index'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
    if not b:raise ValueError(m)
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def write(p,x):
    t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n');os.replace(t,p)
def winner(rows,closed):
    if not closed or not rows:return None
    eligible=[i for i,lo,hi in rows if lo is not None and hi is not None and all(j==i or (h is not None and lo>h) for j,l,h in rows)]
    check(len(eligible)<=1,'multiple winners');return eligible[0] if eligible else None
def audit_models(d):
    seen={};summary=collections.Counter();records=[]
    for mid,p in d.execute('select id,payload from prior.model order by id'):
        m=json.loads(p);check(mid==m['id'],'model ID');comp=m['component'];readings=[];freq=[];issues=[]
        for r in m['readings']:
            sc=json.loads(r['scope']);check(sc[0]==m['familyId'] and sc[3]==m['language'],'model scope mismatch');check(r['scope'] not in seen,'reading in multiple recorded models');seen[r['scope']]=mid
            prior=d.execute('select payload from prior.scoped_decision where id=?',(r['scope'],)).fetchone();check(prior is not None,'missing reading scope')
            v=json.loads(prior[0]);check(v['scope']['lexemeId']==r['lexemeId'] and v['scope']['senseId']==r['senseId'],'canonical reading ID changed')
            state=d.execute('select eligibility,working_membership from cat.decision where id=?',('prior:'+r['scope'],)).fetchone();check(state is not None,'missing decision')
            valid=False
            for a in r.get('alternatives',[]):
                chain=a.get('chain',[]);first=next((x for x in chain if x.get('component')),None)
                if a.get('complete') and first and first.get('component')==comp['id'] and a.get('component')==comp['id']:valid=True
            if not valid:issues.append({'scope':r['scope'],'reason':'no_replayed_complete_first_component_path'})
            interval=(v.get('frequency') or {}).get('interval');interval=interval if isinstance(interval,list) and len(interval)==2 else [None,None]
            if state[1] and state[0]=='eligible' and valid:freq.append((r['scope'],*interval))
            readings.append({'scope':r['scope'],'lemma':r['lemma'],'first_component_replayed':valid,'eligibility':state[0],'working_membership':bool(state[1]),'F':interval})
        closed=bool(m.get('modelPoolClosed')) and not issues;rep=winner(freq,closed)
        status='certified' if rep else 'open_pool' if not closed else 'frequency_overlap_or_no_working_member'
        if m.get('representative') and m['representative']!=rep:issues.append({'reason':'archived_representative_not_certified_by_current_inputs'})
        rec={'id':mid,'family':m['familyId'],'language':m['language'],'component':comp,'readings':readings,'archived_model_pool_closed':bool(m.get('modelPoolClosed')),'archived_representative':m.get('representative'),'representative':rep,'status':status,'issues':issues,'working_readings':len(freq)}
        d.execute('insert into model_audit values (?,?,?,?,?,?)',(mid,m['familyId'],m['language'],status,rep,canon(rec)))
        records.append(rec);summary[status]+=1;summary['readings']+=len(readings);summary['first_component_paths_replayed']+=sum(x['first_component_replayed'] for x in readings);summary['working_readings']+=len(freq)
    return dict(summary),records

def main():
    t=time.monotonic();catalog=O/'experimental-index.sqlite';owner=json.loads((O/'owner-decisions.json').read_text());check(sha(catalog)==owner['catalog_sha256_after'],'owner catalog pin')
    dest=O/'validation-worklist.sqlite';tmp=dest.with_suffix('.partial');check(not dest.exists() and not tmp.exists(),'preserve existing checkpoint; use fresh output')
    d=sqlite3.connect(tmp);d.execute('pragma cache_size=-32768');d.execute('pragma temp_store=FILE');d.execute('pragma foreign_keys=on');d.execute('pragma synchronous=FULL')
    shards={'cat':catalog,'rel':O/'relation/relation-context.sqlite','form':O/'formation/formation-frontier.sqlite','f':O/'freq100/frequency.sqlite','prior':O/'prior-decisions.sqlite'}
    for k,p in shards.items():d.execute('attach database ? as '+k,(ro(p),))
    d.executescript('''create table unit_task(id text primary key, source_role text not null, source_language text, candidate_count integer not null, prior_alignment_count integer not null, normative_status text not null) without rowid;
    create table candidate_task(id text primary key,unit text not null references unit_task(id),language text not null,route_status text not null,formation_status text not null,exact_spelling_readings integer not null,other_linked_readings integer not null,positive_spelling_IPM integer not null,F_lower real,F_upper real,scoped_decision_count integer not null,next_task text not null) without rowid;
    create table source_reading_identity(id text primary key,edition text not null,line integer not null,slot integer not null,language text not null,word text not null,pos text,reading_status text not null,raw_sha256 text not null,canonical_identity_status text not null) without rowid;
    create table model_audit(id text primary key,family text,language text,status text,representative text,payload text) without rowid;
    create table known_normative_record(id text primary key,source text,form text,meaning text,kind text,state text,payload text) without rowid;
    create table meta(key text primary key,value text);''')
    with d:
        d.execute('''insert into unit_task with c as(select unit,count(*) n from cat.candidate group by unit),a as(select unit,count(*) n from cat.alignment group by unit) select u.id,u.source_role,u.language,coalesce(c.n,0),coalesce(a.n,0),case when a.n>0 then 'existing_plan_alignment_not_normatively_accepted' else 'normative_type_and_identity_unassessed' end from cat.unit u left join c on c.unit=u.id left join a on a.unit=u.id''')
        d.execute('''insert into source_reading_identity select r.id,r.edition,r.line,r.slot,a.language,a.word,a.pos,r.reading_status,a.raw_sha256,'source_identity_only' from cat.source_reading r join cat.source_article a using(edition,line)''')
    print('Unit and source-reading ledger populated',flush=True)
    d.executescript('''create temp table reading_support(candidate text primary key,exact_count integer,other_count integer) without rowid;
    insert into reading_support select candidate,sum(exact_link),sum(1-exact_link) from (select k.candidate,r.edition,r.line,r.slot,max(case when a.language=c.language and a.word=c.word and k.channel in ('exact','same_language_exact_spelling','explicit_language_qualified_etymology_link') then 1 else 0 end) exact_link from cat.article_link k join cat.source_reading r using(edition,line) join cat.source_article a using(edition,line) join cat.candidate c on c.id=k.candidate where r.reading_status='unmarked_reading' group by k.candidate,r.edition,r.line,r.slot) group by candidate;
    create temp table positive(language text,word text,mode text,primary key(language,word,mode)) without rowid;
    insert into positive select distinct h.language,h.word,h.mode from f.hit h join f.raw r using(source,rank) where h.match='exact' and r.ipm>0;
    create temp table fstat(candidate text primary key,positive integer,lo real,hi real) without rowid;
    insert into fstat select cp.candidate,max(p.word is not null),min(f.F_low),max(f.F_high) from f.candidate_profile cp join f.profile f using(language,word,mode) left join positive p using(language,word,mode) group by cp.candidate;
    create temp table decision_count(candidate text primary key,n integer) without rowid;
    insert into decision_count select candidate,count(*) from cat.decision_candidate group by candidate;''')
    print('Dictionary and frequency joins complete',flush=True)
    with d:
        d.execute('''insert into candidate_task select c.id,c.unit,c.language,coalesce(r.route_status,'typed_source_proposal'),coalesce(m.source_model_status,'typed_source_formation_unassessed'),coalesce(s.exact_count,0),coalesce(s.other_count,0),f.positive,f.lo,f.hi,coalesce(dc.n,0),case when dc.n>0 then 'reviewed_scope_available_not_all_readings' when u.prior_alignment_count=0 then 'normative_alignment_required' when coalesce(s.exact_count,0)=0 then 'exact_lexical_reading_required' else 'etymology_and_non_deformation_proof_required' end from cat.candidate c join unit_task u on u.id=c.unit join fstat f on f.candidate=c.id left join reading_support s on s.candidate=c.id left join decision_count dc on dc.candidate=c.id left join rel.candidate_path r on r.anchor=substr(c.unit,3) and c.source_id=r.native_id and c.channel='etymdb' left join form.candidate m on m.anchor=r.anchor and m.native_id=r.native_id''')
        audit=json.loads((R/'code/scaling-stage-6.1/normative-input-scope-audit.json').read_text())
        for x in audit['rootCatalogue']['ids']:
            state='excluded_associative_root_by_owner_type' if x.get('ruling') and x['ruling']['type']=='internationalism' else 'bound_nonstandalone' if not x['standalone'] else 'type_pending'
            d.execute('insert into known_normative_record values (?,?,?,?,?,?,?)',(x['rootId'],'root_catalogue',x['word'],x['meaning'],'root',state,canon(x)))
        for x in audit['affixCatalogue']['ids']:
            d.execute('insert into known_normative_record values (?,?,?,?,?,?,?)',(x['id'],'affix_candidate_catalogue',x['form'],x['meaning']['ru'],x['type'],'candidate_function_pending',canon(x)))
        for x in audit['publicAcceptedCards']['ids']:
            d.execute('insert into known_normative_record values (?,?,?,?,?,?,?)',(x['id'],'accepted_lexical_card',x['word'],x['translation'],x['type'],'accepted_lexical_card_not_necessarily_associative',canon(x)))
        for i,p in d.execute('select id,payload from prior.plan'):
            x=json.loads(p);d.execute('insert into known_normative_record values (?,?,?,?,?,?,?)',('plan:'+i,'prior_compiled_plan',x['form'],x['meaning'],x['kind'],x['policy']['state'],p))
        model_summary,models=audit_models(d)
        d.execute('insert into meta values (?,?)',('policy',POLICY));d.execute('insert into meta values (?,?)',('catalog_sha256',sha(catalog)));d.execute('insert into meta values (?,?)',('scope','Complete source task census; no new membership inferred.'))
    for tab,n in [('unit_task',233933),('candidate_task',923525),('source_reading_identity',220113)]:check(d.execute('select count(*) from '+tab).fetchone()==(n,),tab+' coverage')
    check(d.execute("select count(*) from candidate_task where route_status<>'typed_source_proposal'").fetchone()==(910214,),'native route coverage')
    check(d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall(),'worklist integrity')
    stats={'schema':'stage64-worklist-audit/1','policy':POLICY,'input_sha256':{k:sha(p) for k,p in shards.items()},'unit_tasks':dict(d.execute('select normative_status,count(*) from unit_task group by normative_status')),'candidate_tasks':dict(d.execute('select next_task,count(*) from candidate_task group by next_task')),'route_counts':dict(d.execute('select route_status,count(*) from candidate_task group by route_status')),'formation_counts':dict(d.execute('select formation_status,count(*) from candidate_task group by formation_status')),'per_language':[list(x) for x in d.execute('select language,count(*),sum(exact_spelling_readings>0),sum(other_linked_readings>0),sum(positive_spelling_IPM),sum(scoped_decision_count>0) from candidate_task group by language order by language')],'per_language_columns':['language','candidates','exact_spelling_reading_available','other_linked_reading_available','positive_spelling_IPM','scoped_decision_available'],'known_register_records':dict(d.execute('select source,count(*) from known_normative_record group by source')),'known_register_records_may_overlap':True,'models':model_summary,'source_readings':220113,'new_canonical_memberships':0,'new_canonical_models':0,'scientific_acceptance':False,'stage64_complete':False,'production_changed':False,'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    d.close();os.replace(tmp,dest);stats['worklist_sha256']=sha(dest);stats['worklist_bytes']=dest.stat().st_size
    write(O/'worklist-receipt.json',stats);write(O/'recorded-model-audit.json',models);print(canon(stats),flush=True)
if __name__=='__main__':main()
