#!/usr/bin/env python3
"""Conservative normalized head evidence; pinned inventories and exact existing locators."""
import base64,collections,gzip,hashlib,json,unicodedata,zipfile
from pathlib import Path
from resolve_head_ipm import require,gate,POS,PINS
from full_scan import sha,canon
BASE='cf55bb285f91455b39998c05e5abd6a6dd1bdaf51cb3fdb6a01fe66d3991e703'
TARGET='58748b4c3c8715453cf8d8be3b20bbf176daba92c4134a0359016eae17fd86dc'
def key(w):return unicodedata.normalize('NFC',w.strip().lower())
def read_heads(folder,wanted):
 heads=collections.defaultdict(lambda:collections.defaultdict(list));forms=collections.defaultdict(set);locks={}
 for p in sorted(folder.glob('*.zip')):
  with zipfile.ZipFile(p) as z:
   r=json.loads(z.read('receipt.json'));ed=r['edition'];pin=r['source_sha256'];require(ed not in locks and r['status']=='complete_edition_scan' and pin==PINS[ed] and r['prior_pin_match'] and r['target_sha256']==TARGET,'inventory lock');data=z.read('records.jsonl.gz');require(hashlib.sha256(data).hexdigest()==r['records_gzip_sha256'],'gzip lock');raw=gzip.decompress(data);require(hashlib.sha256(raw).hexdigest()==r['record_output_sha256'],'record lock');n=direct=reverse=last=0
   for line in raw.splitlines():
    x=json.loads(line);b=base64.b64decode(x['raw_base64'],validate=True);require(hashlib.sha256(b).hexdigest()==x['raw_sha256'] and x['edition']==ed and last<x['line']<=r['counts']['lines'],'locator');last=x['line'];d=json.loads(b);l,w=x['language'],x['word'];require(d['word']==w and d['lang_code']==l and (ed=='en' or l==ed),'identity');n+=1;direct+=x['normalized_direct'];reverse+=bool(x['reverse_form_hits']);k=key(w)
    if x['normalized_direct']:
     senses=d.get('senses',[]);alt=lambda s:bool(s.get('alt_of') or s.get('form_of') or set(s.get('tags',[]))&{'form-of','alt-of'});nlex=sum(bool(s.get('glosses') or s.get('raw_glosses')) and not alt(s) for s in senses)
     heads[l,k][ed].append({'edition':ed,'source_sha256':pin,'line':x['line'],'raw_sha256':x['raw_sha256'],'artifact':p.name,'exact_target':True,'word':w,'pos':d['pos'],'lexical':nlex,'senses':len(senses),'form_or_alias_senses':sum(alt(s) for s in senses),'etymology_number':d.get('etymology_number'),'etymology_present':bool(d.get('etymology_text') or d.get('etymology_texts')),'entry_is_form_or_alias':bool(set(d.get('tags',[]))&{'form-of','alt-of'})})
    for hit in x['reverse_form_hits']:forms[l,hit].add(w)
   require(n==r['counts']['records'] and direct==r['counts']['direct'] and reverse==r['counts']['reverse'],'record census');locks[ed]={**r,'artifact_sha256':sha(p),'artifact':p.name};print('verified complete inventory',ed,n,flush=True)
 require(set(locks)==set(PINS),'six complete locked inventories required')
 return heads,forms,locks

# Reuse exact archived dictionary authority when the only failure of the previous
# gate is its requirement for a Wiktextract hash. No competing heads may remain.
from urllib.parse import urlparse, unquote, parse_qs
HOSTS={'en':{'www.merriam-webster.com':'/dictionary/','www.oxfordlearnersdictionaries.com':'/definition/english/','www.etymonline.com':'/word/','www.dictionary.com':'/browse/'},'de':{'www.duden.de':'/rechtschreibung/'},'fr':{'www.cnrtl.fr':('/definition/','/etymologie/'),'usito.usherbrooke.ca':'/définitions/'},'es':{'dle.rae.es':'/'},'it':{'www.treccani.it':'/vocabolario/'},'ru':{'gufo.me':'/dict/vasmer/','lexicography.online':'/etymology/vasmer/','gramota.ru':'/poisk'}}
def exact_locator(language,word,p):
 if p.get('authority')!='exact_confirmed_archive_scope' or p.get('language')!=language or p.get('word')!=word or not p.get('gloss'):return []
 loc=[x.get('source') for x in p.get('evidence_locators',[]) if isinstance(x,dict)]
 s=p.get('source')
 if isinstance(s,dict):loc += [s.get('publisher')]+s.get('publishers',[])
 out=[]
 for x in loc:
  if not isinstance(x,str):continue
  u=urlparse(x);prefix=HOSTS[language].get(u.netloc);path=unquote(u.path)
  if u.scheme!='https' or not prefix:continue
  prefixes=(prefix,) if isinstance(prefix,str) else prefix
  if not any(path.startswith(t) for t in prefixes):continue
  if u.netloc=='gramota.ru':candidate=parse_qs(u.query).get('query',[''])[0]
  else:candidate=path.rstrip('/').rsplit('/',1)[-1]
  if candidate==word:out.append(x)
 return sorted(set(out))
def normalized_gate(l,w,by,wc,ms,forms):
 if any(x['word']!=w for xs in by.values() for x in xs):return 'competing_case_or_spelling_head'
 reason=gate(l,w,by,wc,ms,forms)
 if reason=='no_existing_exact_dictionary_locator' and ms and all(exact_locator(l,w,p) for _,p in ms):return None
 return reason
def exact_point(o,old,w):
 rows=o['exact_rows']+o['variant_rows']
 if len(rows)!=1 or key(rows[0][1])!=key(w):return None
 a=rows[0][2]
 if a<old[0] or (old[1] is not None and a>old[1]):raise ValueError('prior source-specific evidence contradicts whole lexical bucket')
 return [a,a] if old!=[a,a] else None

import argparse,contextlib,itertools,os,sqlite3,tempfile
from full_scan import recalc,meet,gzwrite
from resolve_head_ipm import rank_update,TABLES
def run(base,folder,out):
 require(sha(base)==BASE,'input lock');require(not out.exists(),'output exists');out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();old=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(d/'index.sqlite');old.backup(c);c.execute('pragma foreign_keys=on');lex=list(old.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme order by id'));wanted=collections.defaultdict(set);wc=collections.Counter();groups=collections.defaultdict(list);cfg={i:json.loads(p)['lock'] for i,p in old.execute('select id,payload from ipm_source')};members=collections.defaultdict(list);obs=collections.defaultdict(dict)
  for i,l,w,lo,hi,p in lex:wanted[l].add(w);wc[l,key(w)]+=1;groups[l,key(w)].append((i,w,lo,hi,p))
  for i,s,p in old.execute('select m.lexeme_id,m.id,m.payload from membership m join binding b on m.id=b.membership_id order by m.id'):members[i].append((s,json.loads(p)))
  for i,s,p in old.execute('select lexeme_id,source_id,payload from stage643_ipm_rescan order by lexeme_id,source_id'):obs[i][s]=json.loads(p)
  heads,forms,locks=read_heads(folder,wanted);stats=collections.Counter();proofs=[];held=[];changed=set()
  shared={}
  for (l,k),group in sorted(groups.items()):
   if len(group)<2 or (l,k) not in heads:continue
   by=heads[l,k];new=[];valid=True
   # All separate IDs must refer to the same sole, attested dictionary head.
   # Frequency is shared as a head-level property, never summed across IDs.
   for i,w,lo,hi,p in group:
    if normalized_gate(l,w,by,1,members.get(i,[]),forms.get((l,k),set())) is not None:valid=False;break
    v=json.loads(p)
    if v.get('conflicts'):valid=False;break
    try:
     ipm=dict(v['IPM'])
     for sid,iv in sorted(ipm.items()):
      z=exact_point(obs[i][sid],iv,w)
      if z is not None:ipm[sid]=z
     f,_=recalc({sid:cfg[sid] for sid in ipm},ipm);f=meet(f,[lo,hi])
     for _,iv in v.get('legacy_F_constraints',[]):f=meet(f,iv)
    except ValueError:valid=False;break
    new.append(i)
   if valid:
    for i in new:shared[i]=sorted(new)
  c.execute('create table stage643_exact_external_head_ipm(lexeme_id text not null,source_id text not null,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid')
  for i,l,w,lo,hi,p in lex:
   v=json.loads(p);by=heads.get((l,key(w)),{});ms=members.get(i,[]);reason=normalized_gate(l,w,by,(1 if i in shared else wc[l,key(w)]),ms,forms.get((l,key(w)),set()))
   if reason is None and v.get('conflicts'):reason='prior_frequency_conflict'
   if reason:stats[l,reason]+=1;continue
   ipm=dict(v['IPM']);new=[]
   try:
    for s,iv in sorted(ipm.items()):
     o=obs[i][s];require(o['source_sha256']==cfg[s]['sha256'] and cfg[s]['language']==l and cfg[s]['lemmatization'],'frequency source lock');z=exact_point(o,iv,w)
     if z is None:continue
     new.append({'lexeme':i,'word':w,'language':l,'source':s,'source_sha256':cfg[s]['sha256'],'prior_IPM':iv,'IPM':z,'raw_exact_row':(o['exact_rows']+o['variant_rows'])[0],'shared_lexical_head_ids':shared.get(i,[i]),'head_frequency_must_not_be_summed_across_ids':True,'dictionary_head_inventory':[x for e,xs in sorted(by.items()) for x in xs],'matched_memberships':[scope for scope,p0 in ms if any(x['raw_sha256'] in canon(p0) for xs in by.values() for x in xs) or exact_locator(l,w,p0)],'prior_exact_authority_locators':{scope:exact_locator(l,w,p0) for scope,p0 in ms},'scope':'complete_pinned_normalized_dictionary_with_exact_archive_authority_or_raw_hash_lexical_head_aggregate_not_sense_or_token_level_tag','sense_IPM_certified':False,'original_token_level_POS_certified':False,'evidence_id':f'stage643-exact-external-head:{i}:{s}'})
     ipm[s]=z
    if not new:stats[l,'no_new_literal_exact_points']+=1;continue
    f,cats=recalc({s:cfg[s] for s in ipm},ipm);final=meet(f,[lo,hi])
    for _,iv in v.get('legacy_F_constraints',[]):final=meet(final,iv)
   except ValueError as exc:stats[l,'prior_evidence_conflict_held']+=1;held.append({'lexeme':i,'word':w,'language':l,'reason':str(exc)});continue
   v.update(IPM=ipm,source_F=f,categories=cats,F=final,typed_frequency=True)
   for proof in new:
    sid=proof['source'];a=proof['IPM'][0];ev=json.loads(c.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,sid)).fetchone()[0]);ev.setdefault('proofs',[]).append(proof);v.setdefault('source_evidence',[]).append(proof)
    c.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state=?,evidence=? where lexeme_id=? and source_id=?',(a,a,a,'dictionary_supported_lexical_point',canon(ev),i,sid));c.execute('insert into stage643_exact_external_head_ipm values(?,?,?)',(i,sid,canon(proof)))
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
  r={'schema':'stage643-exact-external-head-aggregate/1','input_index_sha256':BASE,'dictionary_artifacts':locks,'counts_by_language':{l:{k:n for (l0,k),n in sorted(stats.items()) if l0==l} for l in PINS},'new_lexemes':len(changed),'shared_head_id_groups':len({tuple(g) for g in shared.values()}),'shared_head_ids':len(shared),'new_dictionary_supported_IPM_points':len(proofs),'held_conflicts':len(held),'rank_counts':ranks,'frequency_counts':dict(zip(['pairs','unknown_upper','lexical_points_total','equal_bounds'],counts)),'owner_decisions_changed':0,'membership_changes':0,'binding_changes':0,'sense_IPM_certified':False,'global_certified':0,'production_changed':False,'stage_completed':False,'output_hashes':{p.name:sha(p) for p in sorted(d.iterdir())}}
  (d/'receipt.json').write_text(canon(r)+'\n');os.replace(d,out)
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--dictionary-artifacts',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(canon(run(a.index,a.dictionary_artifacts,a.out)))
