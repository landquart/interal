"""Route expensive checks, never promote a form from corpus upper bounds or from an etymological suggestion alone."""
import sqlite3,json,gzip,pathlib,shutil,hashlib,sys,time,collections
from associative_candidate_selector import LANGS,TH
src,ref,shared,extra,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
assert sha(src)=='f4a9ec64e85cced90350f2d99e8dddcb1f16b1f3154366c8222e4cd093c6ef29'
s=time.monotonic();z=json.loads(gzip.decompress(pathlib.Path(shared).read_bytes()));fr=json.loads(gzip.decompress(pathlib.Path(extra).read_bytes()));assert len(z['descendants'])==4052 and len(fr['rows'])==36067
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
c.executescript("""create table selection_word_dependency(target text,lang text,word_key text,primary key(target,lang,word_key)) without rowid;
create index selection_word_demand_by_key on selection_word_dependency(lang,word_key,target);
create table selection_direct_ancestry_key(origin_id int,lang text,word_key text,primary key(origin_id,lang,word_key)) without rowid;
create table selection_national_precheck(target text,origin_id int,lang text,related_available int,above_lemma_floor int,below_lemma_floor int,no_rank_observation int,old_derivative_lookup int,primary_status text not null,primary key(target,origin_id,lang)) without rowid;
create table selection_expensive_work(target text,origin_id int,case_scope text,high_primary_languages int,observed_below_languages int,other_prior_derivative_languages int,work text,primary key(target,origin_id)) without rowid;
create index selection_expensive_by_job on selection_expensive_work(work,target);
create table selection_rank_dependency_source(context text primary key,checksum text) without rowid;""")
c.executemany('insert into selection_rank_dependency_source values(?,?)',[('shared_word_and_origin_intersections',sha(shared)),('new_verified_cache',sha(extra))])
g=z['targets'];D={};role={}
for t,groups in g.items():
 for l,vals in groups.items():
  c.executemany('insert into selection_word_dependency values(?,?,?)',[(t,l,k) for k in vals]);groups[l]=set(vals)
for raw,vs in z['descendants'].items():
 i=int(raw);dd=collections.defaultdict(set)
 for l,k in vs:dd[l].add(k);c.execute('insert into selection_direct_ancestry_key values(?,?,?)',(i,l,k))
 D[i]=dd
for k,l,mask,v in fr['rows']:
 assert not c.execute('select 1 from national_primary_frequency_cache where key_id=?',(k,)).fetchone()
 c.execute('insert into national_primary_frequency_cache values(?,?,?,?,?)',(k,l,'',mask,v))
counts={k:upper for k,upper in c.execute('select key_id,upper_observed_ipm from national_primary_frequency_cache')}
named={(t,i):[action,{l for l,w in json.loads(proof)}] for t,i,action,proof in c.execute('select target,origin_id,action,source_evidence from candidate_selector_blind_named')}
G={(t,i) for i,t in c.execute('select origin_id,target from selection_gloss_target')};keys=sorted(set(named)|G)
known3={t for t,i in named if named[t,i][0]=='exclude_known_type3'}
boundary={i for i, in c.execute('select origin_id from selection_attested_source_boundary')}
for t,i in keys:
 kind='both' if (t,i) in G and (t,i) in named else 'named_R22' if (t,i) in named else 'gloss'
 old,der=named.get((t,i),['',set()]);high=low=rem=0;data=[]
 for l in LANGS:
  checked=set(g.get(t,{}).get(l,set())) & D[i].get(l,set());r=[counts.get(w) for w in checked];T=TH[t[-1]]
  a=sum(q is not None and q>=T for q in r);b=sum(q is not None and q<T for q in r);nul=sum(q is None for q in r)
  state='verify_exact_meaning_form_POS_and_alternate_options' if a else 'only_observed_candidates_low_not_exhaustive' if b and not nul else 'no_confirmed_national_primary_coverage'
  high+=int(a>0);low+=int(b>0 and not a and not nul);rem+=int(l in der and not a)
  data.append((t,i,l,len(r),a,b,nul,int(l in der),state))
 c.executemany('insert into selection_national_precheck values(?,?,?,?,?,?,?,?,?)',data)
 if old=='new_native_ordinary_candidate':job='already_native'
 elif t in known3:job='exclude_exact_higher_type'
 elif old=='disproved_original_derivative_route':job='reject_exact_disproved_route'
 elif old=='reuse_exact_source_and_scope':job='reuse_prior_case_and_its_followups'
 elif i in boundary:job='reuse_attested_segmentation_then_test_the_actual_base'
 elif high>=4 and rem>=1:job='hybrid_priority_verify_primary_POS_then_only_nonfull_derivative'
 elif high>=4:job='four_primary_leads_verify_applicable_POS_not_yet_hybrid'
 elif low>=3 and len(der)>=3:job='ordinary_priority_verify_exhaustion_then_only_nonfull_derivatives'
 elif len(der)>=3:job='three_derivative_leads_but_must_verify_primaries_first'
 else:job='confirm_candidate_and_six_country_primaries_first'
 c.execute('insert into selection_expensive_work values(?,?,?,?,?,?,?)',(t,i,kind,high,low,rem,job))
c.executescript("""create view selection_pending_hybrid_review as select * from selection_expensive_work where work='hybrid_priority_verify_primary_POS_then_only_nonfull_derivative';
create view selection_pending_ordinary_review as select * from selection_expensive_work where work='ordinary_priority_verify_exhaustion_then_only_nonfull_derivatives';
create view selection_dependency_senses as select lang,word_key,target from selection_word_dependency;
create view selection_genuinely_eligible_derivative_work as select candidate,lang,job from candidate_selector_next_action where job='verify_national_derivatives';""")
summary=dict(unique_pairs=len(keys),distinct_targets_in_these_pairs=len({t for t,i in keys}),shared_origins=len(D),word_target_links=c.execute('select count(*) from selection_word_dependency').fetchone()[0],new_frequency_keys=len(fr['rows']),reused_frequency_keys=fr['reused'],incoming_national_words=fr['distinct_requested'],new_positive_frequency_loci=fr['observations'],countries_paired=len(keys)*6,work=dict(c.execute('select work,count(*) from selection_expensive_work group by 1')),all_native=c.execute('select count(*) from unified_index_family_catalog').fetchone()[0])
assert c.execute("select count(*) from selection_national_precheck where primary_status in ('full','nonfull')").fetchone()==(0,) and summary['all_native']==171
assert not c.execute("select 1 from selection_genuinely_eligible_derivative_work j join candidate_selector_country s using(candidate,lang) where s.state!='nonfull_needs_derivative' limit 1").fetchone()
assert c.execute('select count(*) from reference140_family').fetchone()==(140,)
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
pathlib.Path('r78-routing-summary.json').write_text(json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2)+'\n');c.commit();c.close();print(summary,'time',round(time.monotonic()-s,3),'SHA',sha(dst))
