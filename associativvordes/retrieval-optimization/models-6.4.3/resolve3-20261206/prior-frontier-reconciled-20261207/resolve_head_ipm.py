#!/usr/bin/env python3
"""Research-only exact lexical-head IPM allocation. Reuses locked dictionary inventory.
No single-sense or token-level frequency certification; no membership/model changes.
"""
import argparse,collections,contextlib,gzip,hashlib,itertools,json,os,sqlite3,tempfile,zipfile
from pathlib import Path
from full_scan import canon,recalc,meet,sha,gzwrite
BASE='ad5281ef6263540b81ba6278b1f980cae44ae2f9c6d30726d3207fc7ebab5f6a'
ARTIFACTS={'en':15888429424,'es':15887999011,'de':15888987561,'ru':15889247612,'it':15889828879,'fr':15890127675}
PINS={'en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'}
# French SHA below is the actual full source lock.
PINS['fr']='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
POS={'noun','verb','adj','adv'}
TABLES={'stage643_model_rank':'F-only-representatives.jsonl.gz','stage643_working_rank':'working-F-only-representatives.jsonl.gz'}
def require(b,msg):
 if not b:raise ValueError(msg)
def read_heads(folder,wanted):
 import base64
 heads=collections.defaultdict(lambda:collections.defaultdict(list));locks={};forms=collections.defaultdict(set)
 for ed,aid in sorted(ARTIFACTS.items()):
  p=folder/f'github-actions-artifact-{aid}.zip'
  with zipfile.ZipFile(p) as z:
   r=json.loads(z.read('receipt.json'));pin=r['source_sha256'];require(r['edition']==ed and r['status']=='complete_edition_scan' and r['original_pin_match'] and pin==r['expected_original_sha256'],'dictionary lock');require(pin==PINS[ed],'prior source pin '+ed)
   h=hashlib.sha256();n=exact=last=0
   with z.open('records.jsonl.gz') as gz,gzip.GzipFile(fileobj=gz) as fp:
    for line in fp:
     h.update(line);n+=1;x=json.loads(line);exact+=x['exact_target_head'];require(x['edition']==ed and x['source_sha256']==pin and x['line']>last and x['line']<=r['counts']['lines'],'source locator');last=x['line'];raw=base64.b64decode(x['raw_base64'],validate=True);require(hashlib.sha256(raw).hexdigest()==x['raw_sha256'],'raw line hash');d=json.loads(raw);l,w=x['language'],x['word'];require(d['word']==w and d['lang_code']==l,'head identity')
     if w in wanted.get(l,set()):
      senses=d.get('senses',[]);alt=lambda s:bool(s.get('alt_of') or s.get('form_of') or set(s.get('tags',[]))&{'form-of','alt-of'});nlex=sum(bool(s.get('glosses') or s.get('raw_glosses')) and not alt(s) for s in senses)
      heads[l,w][ed].append({'edition':ed,'source_sha256':pin,'line':x['line'],'raw_sha256':x['raw_sha256'],'artifact':aid,'exact_target':x['exact_target_head'],'pos':d['pos'],'lexical':nlex,'senses':len(senses),'form_or_alias_senses':sum(alt(s) for s in senses),'etymology_number':d.get('etymology_number'),'etymology_present':bool(d.get('etymology_text') or d.get('etymology_texts')),'entry_is_form_or_alias':bool(set(d.get('tags',[]))&{'form-of','alt-of'})})
     if l in wanted:
      for f in d.get('forms',[]):
       v=f.get('form');tags=set(f.get('tags',[]))
       if v in wanted[l] and v!=w and tags&{'plural','singular','past','present','participle','gerund','infinitive','comparative','superlative','first-person','second-person','third-person','feminine','masculine','dative','genitive','accusative','instrumental','nominative','locative','vocative','imperative'} and not tags&{'romanization','table-tags'}:forms[l,v].add(w)
   require(h.hexdigest()==r['record_output_sha256'] and n==r['counts']['records'] and exact==r['counts']['exact_target'],'dictionary output census')
   locks[ed]={'artifact':aid,'artifact_sha256':sha(p),'source_sha256':pin,'record_output_sha256':h.hexdigest(),'record_count':n,'exact_target_records':exact,'source_line_count':r['counts']['lines'],'target_pin':r['target_pin'],'source_role':r['source_role'],'source_url':r['source_url'],'license':r['license']}
   print('verified dictionary',ed,n,flush=True)
 return heads,forms,locks

def single(xs):return len(xs)==1 and xs[0]['exact_target'] and xs[0]['lexical']>0 and xs[0]['senses']==xs[0]['lexical'] and xs[0]['pos'] in POS and xs[0]['etymology_number'] in (None,1) and not xs[0]['entry_is_form_or_alias']
def gate(l,w,by,wc,ms,forms):
 native=by.get(l,[]);eng=by.get('en',[])
 if wc!=1:return 'multiple_index_lexeme_ids'
 if not single(native):return 'native_exact_head_inventory_not_single'
 if l!='en' and (not single(eng) or native[0]['pos']!=eng[0]['pos']):return 'english_and_native_head_not_agreed'
 if not any(x['etymology_present'] for x in native+eng):return 'no_documented_etymological_head'
 pos=native[0]['pos']
 if any(x['pos']!=pos or x['form_or_alias_senses'] or x['entry_is_form_or_alias'] or x['etymology_number'] not in (None,1) for xs in by.values() for x in xs):return 'competing_dictionary_head_or_form'
 if forms:return 'attested_inflection_of_another_head'
 if not ms:return 'no_confirmed_binding'
 if any(p.get('pos') and p['pos']!=pos for _,p in ms):return 'membership_pos_conflict'
 if not any(x['raw_sha256'] in canon(p) for _,p in ms for xs in by.values() for x in xs):return 'no_existing_exact_dictionary_locator'
 return None

def exact_point(o,old):
 if len(o['exact_rows'])!=1 or o['variant_rows'] or o['observed_exact_spelling_IPM'] is None:return None
 a=o['observed_exact_spelling_IPM'];require(a==o['exact_rows'][0][2] and o['IPM']==[0,a],'exact row interval mismatch')
 if a<old[0] or (old[1] is not None and a>old[1]):raise ValueError('prior source-specific evidence contradicts whole lexical bucket')
 return [a,a] if old!=[a,a] else None

def rank_update(r,freq):
 oldwin=r['documented_representative'];oldposs=set(r['possible_documented_representatives'])
 for x in r['documented_candidates']:x['F'],x['typed_frequency']=freq[x['lexeme']]
 pool={x['lexeme']:x['F'] for x in r['documented_candidates']};floor=max((v[0] for v in pool.values()),default=0);poss=sorted(i for i,v in pool.items() if v[1]>=floor);win=poss[0] if len(poss)==1 else None
 require(set(poss)<=oldposs and (oldwin is None or oldwin==win),'ranking regression')
 for k in ('strict_representative_within_documented_and_recorded_residual_pool','captured_representative_with_previous_coverage'):require(r.get(k) is None or r[k]==win,'prior coverage certificate regression')
 r.update(documented_representative=win,possible_documented_representatives=poss,frequency_bounds=[floor,max((v[1] for v in pool.values()),default=0)],global_certified=False)
 return r,oldwin,oldposs

def run(base,folder,out):
 require(sha(base)==BASE,'input lock');require(not out.exists(),'output exists');out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();old=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(d/'index.sqlite');old.backup(c);c.execute('pragma foreign_keys=on');lex=list(old.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme order by id'));wanted=collections.defaultdict(set);wc=collections.Counter();cfg={i:json.loads(p)['lock'] for i,p in old.execute('select id,payload from ipm_source')};members=collections.defaultdict(list);obs=collections.defaultdict(dict)
  for i,l,w,*_ in lex:wanted[l].add(w);wc[l,w]+=1
  for i,s,p in old.execute('select m.lexeme_id,m.id,m.payload from membership m join binding b on m.id=b.membership_id order by m.id'):members[i].append((s,json.loads(p)))
  for i,s,p in old.execute('select lexeme_id,source_id,payload from stage643_ipm_rescan order by lexeme_id,source_id'):obs[i][s]=json.loads(p)
  heads,forms,locks=read_heads(folder,wanted);stats=collections.Counter();proofs=[];held=[];changed=set()
  c.execute('create table stage643_unique_head_ipm(lexeme_id text not null,source_id text not null,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid')
  for i,l,w,lo,hi,p in lex:
   v=json.loads(p);by=heads.get((l,w),{});ms=members.get(i,[]);reason=gate(l,w,by,wc[l,w],ms,forms.get((l,w),set()))
   if reason is None and v.get('conflicts'):reason='prior_frequency_conflict'
   if reason:stats[l,reason]+=1;continue
   ipm=dict(v['IPM']);new=[]
   try:
    for s,iv in sorted(ipm.items()):
     o=obs[i][s];require(o['source_sha256']==cfg[s]['sha256'] and cfg[s]['language']==l and cfg[s]['lemmatization'],'frequency source lock');z=exact_point(o,iv)
     if z is None:continue
     new.append({'lexeme':i,'word':w,'language':l,'source':s,'source_sha256':cfg[s]['sha256'],'prior_IPM':iv,'IPM':z,'raw_exact_row':o['exact_rows'][0],'dictionary_head_inventory':[x for e,xs in sorted(by.items()) for x in xs],'matched_memberships':[scope for scope,p0 in ms if any(x['raw_sha256'] in canon(p0) for xs in by.values() for x in xs)],'scope':'dictionary_supported_unique_lexical_head_aggregate_not_sense_or_token_level_tag','sense_IPM_certified':False,'original_token_level_POS_certified':False,'evidence_id':f'stage643-head-inventory:{i}:{s}'})
     ipm[s]=z
    if not new:stats[l,'no_new_literal_exact_points']+=1;continue
    f,cats=recalc({s:cfg[s] for s in ipm},ipm);final=meet(f,[lo,hi])
    for _,iv in v.get('legacy_F_constraints',[]):final=meet(final,iv)
   except ValueError as exc:stats[l,'prior_evidence_conflict_held']+=1;held.append({'lexeme':i,'word':w,'language':l,'reason':str(exc)});continue
   v.update(IPM=ipm,source_F=f,categories=cats,F=final,typed_frequency=True)
   for proof in new:
    sid=proof['source'];a=proof['IPM'][0];ev=json.loads(c.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,sid)).fetchone()[0]);ev.setdefault('proofs',[]).append(proof);v.setdefault('source_evidence',[]).append(proof)
    c.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state=?,evidence=? where lexeme_id=? and source_id=?',(a,a,a,'dictionary_supported_lexical_point',canon(ev),i,sid));c.execute('insert into stage643_unique_head_ipm values(?,?,?)',(i,sid,canon(proof)))
   c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*final,canon(v),i));c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id in (select id from membership where lexeme_id=?)',(*final,i));r=json.loads(c.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()[0]);r.update(F=final,IPM=ipm,source_F=f,categories=cats,typed_frequency=True);c.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(r),i));proofs.extend(new);changed.add(i);stats[l,'new_lexeme_aggregates']+=1;stats[l,'new_source_points']+=len(new)
  c.execute('update direct_preferred_model set F_lower=(select F_lower from ipm_lexeme where id=lexeme_id),F_upper=(select F_upper from ipm_lexeme where id=lexeme_id)')
  c.execute('delete from stage643_membership_ipm');c.execute('insert into stage643_membership_ipm select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on m.lexeme_id=s.lexeme_id order by 1,2')
  freq={i:([lo,hi],bool(json.loads(p)['typed_frequency'])) for i,lo,hi,p in c.execute('select id,F_lower,F_upper,payload from ipm_lexeme')};ranks={};gains=[];remaining=[]
  for tab,name in TABLES.items():
   records=[];cnt=collections.Counter()
   for mid,p in old.execute('select model,payload from '+tab+' order by model'):
    r,prev,oldposs=rank_update(json.loads(p),freq);win=r['documented_representative'];poss=r['possible_documented_representatives'];cnt['unique' if win else 'multiple' if poss else 'empty']+=1;cnt['candidate_eliminations']+=len(oldposs)-len(poss);cnt['strict_recorded_pool']+=r['strict_representative_within_documented_and_recorded_residual_pool'] is not None;cnt['captured_prior_coverage']+=r['captured_representative_with_previous_coverage'] is not None
    if win and prev is None:gains.append({'table':tab,'model':mid,'lexeme':win,'F':freq[win][0],'previous_candidates':sorted(oldposs)})
    if not win and tab=='stage643_model_rank':remaining.append({'model':mid,'family':r['family'],'language':r['language'],'candidates':[x for x in r['documented_candidates'] if x['lexeme'] in poss],'reason':'no_confirmed_candidate' if not poss else 'overlapping_F_intervals','global_certified':False})
    records.append(r);c.execute('update '+tab+' set payload=? where model=?',(canon(r),mid))
   gzwrite(d/name,records);ranks[tab]=dict(cnt)
  c.commit();require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity')
  for t in ['membership','lexical_identity','model','residual','owner_model_resolution','intake_identity','archive_group','evidence_event','ipm_source','ipm_spelling','stage643_ipm_rescan','stage643_spelling_rescan','stage643_working_formation','direct_model_review','restored_binding_provenance','suspended_experimental_binding']:
   n=len(old.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,n+1)));require(all(a==b for a,b in itertools.zip_longest(old.execute(q),c.execute(q),fillvalue=object())),'frozen table changed '+t)
  require(c.execute('select membership_id,model_id from binding order by 1').fetchall()==old.execute('select membership_id,model_id from binding order by 1').fetchall(),'binding identity drift')
  for name,rows in [('new-IPM-evidence.jsonl.gz',proofs),('held-conflicts.jsonl.gz',held),('new-representatives.jsonl.gz',gains),('remaining-models.jsonl.gz',remaining)]:gzwrite(d/name,rows)
  gzwrite(d/'all-lexeme-source-IPM.jsonl.gz',({'lexeme':i,'source':s,'IPM':[lo,hi],'state':state,'lexical_point_ipm':point,'raw_observation':json.loads(o)} for i,s,lo,hi,state,point,o in c.execute('select a.lexeme_id,a.source_id,a.ipm_lower,a.ipm_upper,a.state,a.lexical_point_ipm,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) order by 1,2')))
  gzwrite(d/'lexeme-F.jsonl.gz',(json.loads(p) for p, in c.execute('select payload from stage643_frequency_replay order by lexeme_id')))
  gzwrite(d/'frequency-assignment.jsonl.gz',({'scope':m,'source':s,'lexeme':i,'IPM':[lo,hi],'lexical_point_ipm':pt,'observed_spelling_ipm':o,'state':st} for m,s,i,lo,hi,pt,o,st in c.execute('select * from stage643_membership_ipm order by scope,source_id')))
  counts=c.execute('select count(*),sum(ipm_upper is null),sum(lexical_point_ipm is not null),sum(ipm_lower=ipm_upper) from ipm_lexeme_source').fetchone();c.close();old.close();require(sha(base)==BASE,'input changed')
  r={'schema':'stage643-automatic-unique-head-aggregate/1','input_index_sha256':BASE,'dictionary_artifacts':locks,'counts_by_language':{l:{k:n for (l0,k),n in sorted(stats.items()) if l0==l} for l in ARTIFACTS},'new_lexemes':len(changed),'new_dictionary_supported_IPM_points':len(proofs),'held_conflicts':len(held),'rank_counts':ranks,'frequency_counts':dict(zip(['pairs','unknown_upper','lexical_points_total','equal_bounds'],counts)),'owner_decisions_changed':0,'membership_changes':0,'binding_changes':0,'sense_IPM_certified':False,'global_certified':0,'production_changed':False,'stage_completed':False,'output_hashes':{p.name:sha(p) for p in sorted(d.iterdir())}}
  (d/'receipt.json').write_text(canon(r)+'\n');os.replace(d,out)
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--dictionary-artifacts',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(canon(run(a.index,a.dictionary_artifacts,a.out)))
