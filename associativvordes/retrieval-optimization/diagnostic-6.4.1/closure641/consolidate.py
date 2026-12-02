"""Consolidate exact development gap identities; do not promote candidate memberships."""
import collections as C, gzip, hashlib, json, pathlib as P, sys

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):return list(map(json.loads,p.read_text().splitlines()))
def write(p,rs):p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in rs))
def key(r):return tuple(r[k] for k in ('query','language','word'))
def main(root,prev,inp):
 out=root/'consolidated';out.mkdir(exist_ok=True)
 modes=[('run1','historical_variety'),('run1','labelled_historical_origin'),('run1','glemm_explicit_definition'),('hist1','historical_derived')]
 wider=[('run1','labelled_modern_origin'),('hist1','historical_plus_descendants')]
 all_modes=modes+wider+[('run1','glemm_pairs'),('hist1','all_historical_links'),('hist1','full_forms')]
 data={};pins={};replay={}
 for d in ('run','hist'):
  a,b=[json.loads((root/(d+str(i))/'receipt.json').read_text()) for i in (1,2)]
  assert a['output_pins']==b['output_pins'],d
  for n,h in a['output_pins'].items():
   assert sha(root/(d+'1')/n)==sha(root/(d+'2')/n)==h
  replay[d]=len(a['output_pins'])
 for folder,mode in all_modes:
  p=root/folder/(mode+'.jsonl');pins[str(p.relative_to(root))]=sha(p);data[mode]={key(r):r for r in rows(p)}
 primary=C.defaultdict(list);extended=C.defaultdict(list)
 for folder,mode in modes+wider:
  for k,r in data[mode].items():
   assert r['status']=='candidate_only'
   ev={'mode':mode,'witness':r['witness']}
   (primary if (folder,mode) in modes else extended)[k].append(ev)
 union=set(primary)|set(extended)
 diag=rows(prev/'scope_review/diagnostic-800.jsonl');assert len(diag)==len({key(r) for r in diag})==800
 with gzip.open(inp/'frozen.jsonl.gz','rt') as f:dev=[r for r in map(json.loads,f) if r['split']=='development' and r['registered']]
 totals=C.Counter(r['language'] for r in dev);assert len(dev)==7108
 outrows=[];stats=C.defaultdict(C.Counter);reasons=C.Counter();dispositions=C.Counter();provs=[]
 for r in diag:
  k=key(r);l=r['language'];old=r['prior_route'] or r['new_nonexcluded_route'];excluded=r['owner_excluded'];hit=k in primary and not old and not excluded;extra=k in extended and not old and not excluded and not hit
  s=stats[l];s['baseline_misses']+=1;s['previous_added']+=int(old);s['primary_added']+=int(hit);s['extended_added']+=int(extra);s['known_exclusions']+=int(excluded)
  if not (old or hit or extra):
   reasons[r['source_search_reason']]+=1;dispositions[r['archival_disposition']]+=1
  row={**r,'primary_candidate':k in primary,'extended_candidate':k in extended,'primary_new_route':hit,'extended_new_route':extra,'all_experiment_modes':[m for m,x in data.items() if k in x],'membership_changed':False,'scope_binding':'candidate_requires_identity_and_boundary_review' if hit or extra else 'unchanged','remaining_after_extended':not(old or hit or extra)}
  if (hit or extra) and r['family']=='et11:family:da':row['scope_binding']='don_branch_boundary_review_no_authority_transfer'
  outrows.append(row)
  if r['archival_disposition']=='stage11_provisional_evidence':
   num=int(r['id'].split(':')[-1]);state='documented_candidate';note='Prior evidence and exact sense retained; no automatic membership promotion.';sources=[]
   if num in {12962,12963,13043}:state='form_or_alias_not_independent_model';note='Retain surface form, no independent derivational model inferred.'
   if num==12948:state='language_identity_unresolved';note='French exact lemma unverified; English headword and French translation do not establish French transvestite.';sources=['https://www.btb.termiumplus.gc.ca/publications/diversite-diversity-fra.html?wbdisable=false','https://www.larousse.fr/dictionnaires/anglais-francais/transvestite/619515']
   if num==13161:state='reading_unresolved';note='Historical adjective and human examples do not establish requested zoological noun sense.';sources=['https://gufo.me/dict/gallicisms/карнивор']
   if 13005<=num<=13008 or 13050<=num<=13053:
    state='documented_historical_correspondence_boundary_review';note='Latin cum + panis > companio/companionem > compagnon/compagno; regular historical palatalization of n + yod explains gn. The archived pagn boundary is a documented historical candidate; fusion with a derivational element still requires a nondeformation decision. Do not infer membership from this alone.'
    sources=['https://www.cnrtl.fr/definition/compagnon/nom','https://www.dictionnaire-academie.fr/article/A9A0269','https://www.cnrtl.fr/definition/accompagne'] if l=='fr' else ['https://www.treccani.it/vocabolario/compagno2/','https://www.treccani.it/vocabolario/accompagnare/','https://www.treccani.it/enciclopedia/nasali_%28Enciclopedia-dell%27Italiano%29/']
   provs.append({'id':r['id'],'family':r['family'],'language':l,'word':r['word'],'lexeme_id':r['lexeme_id'],'sense_id':r['sense_id'],'state':state,'note':note,'additional_sources':sources,'prior_review_ref':'provisional-source-review.tsv + provisional-source-review-addendum.tsv','membership_changed':False})
 write(out/'all800.jsonl',outrows);write(out/'provisional45.jsonl',provs)
 write(out/'candidate-routes.jsonl',[{'query':k[0],'language':k[1],'word':k[2],'status':'candidate_only','tier':'primary' if k in primary else 'extended_review','witnesses':primary.get(k,[])+extended.get(k,[])} for k in sorted(union)])
 table={}
 for l,t in sorted(totals.items()):
  s=stats[l];b=t-s['baseline_misses'];p=b+s['previous_added'];n=p+s['primary_added'];e=n+s['extended_added'];table[l]={'total':t,'baseline':b,'previous':p,'primary':n,'extended':e,'remaining_extended':t-e,'known_exclusions':s['known_exclusions']}
 rec={'schema':'stage641-consolidated/1','development_only':True,'development_rows':7108,'original_gaps':800,'primary_pairs':len(primary),'extended_union_pairs':len(union),'language_metrics':table,'totals':{k:sum(r[k] for r in table.values()) for k in next(iter(table.values()))},'remaining_by_reason':dict(reasons),'remaining_by_disposition':dict(dispositions),'provisional_states':dict(C.Counter(r['state'] for r in provs)),'replay_identical_outputs':replay,'inputs':pins,'known_excluded_promotions':0,'scientific_false_positive_rate':None,'scientific_recall':None,'new_memberships':0,'production_changed':False,'independent_test_used':False,'full_glemm_scan':True,'full_new_wiktextract_scan':False,'output_pins':{p.name:sha(p) for p in sorted(out.glob('*.jsonl'))}}
 assert rec['totals']['primary']==6551 and rec['totals']['extended']==6564,rec
 assert len(provs)==45 and not any(r['owner_excluded'] and (r['primary_new_route'] or r['extended_new_route']) for r in outrows)
 (out/'receipt.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n');print(json.dumps(rec,ensure_ascii=False,indent=2))
if __name__=='__main__':main(*map(P.Path,sys.argv[1:]))
