"""Benchmark potential dependency impact from withholding the real new7 block. This reports measured lemma coverage, never proof that a particular sense passed its threshold."""
import sqlite3,json,sys,pathlib,collections,hashlib,unicodedata
V="""select k.lang,k.word,max(case when s.phase!='new7' then p.ipm end) previous23,max(p.ipm) all30,sum(case when s.phase='new7' and p.ipm is not null then 1 else 0 end) new7_observed,avg(case when s.phase!='new7' then p.ipm end) mean23,avg(p.ipm) mean30 from (select distinct lang,word from unified_index_native_frequency_keys) k join lexical_ipm p using(lang,word) join source30 s on s.id=p.source group by 1,2"""
def collect(c):
 rows=c.execute(V).fetchall();links=collections.defaultdict(set)
 for fid,l,w in c.execute('select family_id,lang,word from unified_index_native_frequency_keys'):links[l,w].add(fid)
 metrics=collections.defaultdict(collections.Counter);families=collections.defaultdict(set)
 for l,w,old,new,n,mean23,mean30 in rows:
  flags={'all_words':True,'observed_in23':old is not None,'observed_in30':new is not None,'first_positive_observation':old is None and new is not None,'higher_observed_max_after_prior_positive':old is not None and new>old,'new_possible_N_threshold':(old is None or old<3) and new is not None and new>=3,'new_possible_V_threshold':(old is None or old<.5) and new is not None and new>=.5,'no_observation_in_any':new is None,'any_new_source_observation':bool(n),'mean_changed_among_previously_observed':mean23 is not None and abs(mean30-mean23)>1e-12,'mean_changed_with_unchanged_old_max':mean23 is not None and new==old and abs(mean30-mean23)>1e-12}
  for key,yes in flags.items():
   if yes:metrics[l][key]+=1;families[key].update(links[l,w])
 total=sum((x for x in metrics.values()),collections.Counter())
 assert total['observed_in30']-total['observed_in23']==total['first_positive_observation']
 return dict(by_language={l:dict(v) for l,v in sorted(metrics.items())},total=dict(total),affected_distinct_families={k:len(v) for k,v in families.items()})
def delta(c,language,word):
 # Exact national surface; normalization/case variants follow the separately verified observed_key mapping.
 rows=c.execute('select distinct family_id from unified_index_native_frequency_keys where lang=? and word=? union select distinct k.family_id from unified_index_native_frequency_keys k join lexical_ipm p on p.lang=k.lang and p.word=k.word where p.lang=? and p.observed_key=? order by 1',(language,word,language,word)).fetchall()
 k=hashlib.sha256((language+'\0'+unicodedata.normalize('NFC',word).lower()).encode()).hexdigest()[:20]
 searches=[
  ('national_target','select target from selection_word_dependency where lang=? and word_key=?',(language,k)),
  ('national_morph','select target from selection_alt_national_lookup where lang=? and (base_key=? or child_key=?)',(language,k,k)),
  ('modern_etymology','select target from selection_alt_etym_quote where lang=? and source_key=?',(language,k))]
 if language=='en':
  searches.extend([('english_lexical','select target from selection_alt_exact_lexical where child_word_key=? or base_word_key=?',(k,k)),('two_hop','select target from selection_alt_two_hop where source_word_key=?',(k,)),('quality_concept','select target from selection_adj_direct where child_key=?',(k,))])
 affected={name:sorted({r[0] for r in c.execute(sql,args)}) for name,sql,args in searches}
 return {'families':[r[0] for r in rows],'observed_candidate_dependencies':affected,'distinct_known_targets':len(set.union(set(),*(set(v) for v in affected.values()))),'scope':'known dependencies only; newly discovered equivalents and newly recorded senses are separate'}
if __name__=='__main__':
 c=sqlite3.connect(sys.argv[1])
 if len(sys.argv)==4:print(json.dumps(delta(c,*sys.argv[2:]),ensure_ascii=False))
 else:
  d=collect(c);pathlib.Path('r95-new7-impact.json').write_text(json.dumps(d,sort_keys=True,separators=(',',':'))+'\n');print(d['total']);print(d['affected_distinct_families'])
