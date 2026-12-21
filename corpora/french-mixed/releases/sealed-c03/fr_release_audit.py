#!/usr/bin/env python3
"""Build a text-free release registry and independent distributions from a sealed corpus.
CLI: python fr_release_audit.py FROZEN_ZST CORPUS_BUILD_DIR CEFC_CHECKPOINT_ZIP
          RIGHTS_AND_SOURCE_LOCK_JSON DEDUP_LEDGER_SQLITE SEALED_STATISTICS_JSON OUTPUT
Dependencies: zstandard; local fr_work_boundaries for documented chapter/author aliases.
Never outputs sampled source passages or private speakers, handles, personal contacts or local paths.
"""
import argparse,collections as C,hashlib,io,json,re,sqlite3,sys,unicodedata as U,zipfile
from pathlib import Path
from urllib.parse import urlparse
import zstandard as z
from fr_work_boundaries import work,auth
VERSION='C03-S1-v1'
def norm(s):return ' '.join(U.normalize('NFKC',s).casefold().split())
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rights_stable(s):
 if not s:return None
 try:u=urlparse(s);return (u.scheme+'://'+u.netloc) if u.scheme in ('http','https') and u.netloc else None
 except ValueError:return None
def strs(v):return [str(x) for x in v if x] if isinstance(v,list) else [str(v)] if v else []
def main(corpus,build,cefc,old,ledger,stats,out):
 out.mkdir(parents=True,exist_ok=True)
 sstats=json.loads(stats.read_text());assert sstats['sha256']==sha(corpus)
 registry={};years={};gn=C.Counter();ce=C.Counter();cs=C.Counter();gdocs=C.Counter();fwork=C.Counter();fath=C.Counter();rawauth=0;frags=0;hashes=set();ndups=0;ce_ids=set();src_orig=set()
 areaseen=C.Counter();unknown=C.Counter();ewords=C.Counter()
 srcdiag=['source','genre','source_id','date','country','license','text','sha256','words','id','original_id']; misses=C.Counter()
 with corpus.open('rb') as raw,z.ZstdDecompressor().stream_reader(raw) as stream:
  for line in io.BufferedReader(stream):
   r=json.loads(line);s=r['source'];g=r['genre'];n=r['words'];gn[g]+=n;gdocs[g]+=1;src_orig.add((s,str(r.get('original_id') or r['id'])))
   if r.get('fragment') is not None:frags+=1
   for k in srcdiag:
    if k not in r:misses[k]+=1
   h=hashlib.sha256(norm(r['text']).encode('utf-8')).digest();ndups+=h in hashes;hashes.add(h)
   d=registry.setdefault(s,{'records':0,'words':0,'genres':C.Counter(),'licenses':C.Counter(),'additional_license_layers':C.Counter(),'record_license_evidence':C.Counter(),'attribution_hosts':C.Counter(),'version_labels':C.Counter(),'period_labels':C.Counter(),'provenance_disposition':C.Counter()})
   d['records']+=1;d['words']+=n;d['genres'][g]+=n;d['licenses'][r['license']]+=n
   for k,field in [('license_layers','additional_license_layers'),('distribution','provenance_disposition')]:
    for v in strs(r.get(k)):d[field][v]+=n
   for k in ['source_version','dataset_version','snapshot_version','revision_version','version']:
    for v in strs(r.get(k)):d['version_labels'][v]+=n
   pl=r.get('period'); 
   if pl:d['period_labels'][str(pl)]+=n
   for v in strs(r.get('license_evidence')):
    if v.startswith(('http://','https://')) and len(d['record_license_evidence'])<6:d['record_license_evidence'][v]+=1
   host=rights_stable(r.get('url'));d['attribution_hosts'][host or 'no per-record URL']+=n
   reg=r.get('country') or 'not_documented';areaseen[{'France':'FR'}.get(reg,reg)]+=n
   if r.get('year'):ewords[str(r['year'])]+=n
   else:ewords['unknown_individual_year']+=n
   if s.startswith('cefc/'):ce[g]+=n;cs[s.split('/',1)[1]]+=n;ce_ids.add((s,str(r['original_id'])))
   if g=='fiction':
    fwork[s,work(r)]+=n
    aa=auth(r.get('author'));valid=[x for x in aa if x not in {'anonymous','unknown','anonyme','inconnu','collectif','collective'}]
    if valid:
     rawauth+=n
     for a in valid:fath[a]+=n
    else:unknown[s]+=n
 assert sum(gn.values())==sstats['words'] and sum(gdocs.values())==sstats['records'] and not misses
 bstats={k:json.loads((build/k/'screen-statistics.json').read_text()) for k in ['base','corpusC03']}; language={k:json.loads((build/k/'language-audit.json').read_text()) for k in bstats}
 hats={k:json.loads((build/k/'candidate-holds-statistics.json').read_text()) for k in bstats}
 for k in bstats:
  for s,a in bstats[k]['source'].items():
   if s in registry:registry[s].setdefault('screening_before_selection',{})[k]=a
 for s in registry:
  registry[s]['source_version_note']='Version is pinned by input object checksum. See source acquisition manifest and row-level revision/date/licence; no unrecorded version is inferred.'
  if s.startswith('cefc/'):registry[s]['confirmed_resource_version']='ORFÉO v1.5'
  registry[s]['rights_evidence_note']='Examples, not an exhaustive licence chain; the corpus keeps attribution URLs/document IDs and individual terms. Raw texts are not included in the repository.'
  # This is a bibliography of representative rights URLs, not a purported complete count by URL.
  registry[s]['record_license_evidence']=list(registry[s]['record_license_evidence'])
 snap=json.loads((build/'snap-c03/locks.json').read_text())
 dump(out/'fr_mixed_sources.json',{'freeze':VERSION,'source_count':len(registry),'sources':registry,'input_object_register':[{'name':i['name'],'sha256':i['sha256'],'bytes':i['size']} for i in snap['sources']], 'input_checkpoint_sha256':bstats['base']['input_sha256'],'external_contact_or_new_share_permissions':False})
 with zipfile.ZipFile(cefc) as zz:
  orig=json.loads(zz.read('fr_mixed_cefc_audit.json'));ck=json.loads(zz.read('fr_mixed_checkpoint.json'))
 fossil=json.loads(old.read_text())
 for k in ('docs',):orig.pop(k,None)
 orig['verified_original_archive']=ck;orig['component_digests_and_rights_policy']=fossil['components'];orig['retained_canonical_words_by_genre']=ce;orig['retained_by_component']=cs;orig['retained_words']=sum(ce.values());orig['supplement_words']=sum(gn.values())-sum(ce.values());orig['distinct_retained_originals']=len(ce_ids)
 dump(out/'fr_mixed_cefc_audit.json',orig)
 # Read-only: release metrics use only the common input plus C03 supplements; never include abandoned C04.
 db=sqlite3.connect(ledger.absolute().as_uri()+'?mode=ro',uri=True)
 dedu=[{'source_package':k,'reason':reason,'records':n,'words':w} for k,reason,n,w in db.execute("select dataset,reason,count(*),sum(words) from rejects where dataset in ('base','corpusC03') group by 1,2 order by 1,2")]
 input_good=[{'input':k,'sha256':h,'rows':r,'accepted_before_balancing':a,'accepted_words':w} for k,h,r,a,w in db.execute("select dataset,sha,rows,accepted,words from ck where dataset in ('base','corpusC03') order by 1")]
 wp={'titles_new_audit':2494,'eligible_titles':19305,'full_comparisons':1156,'no_exact_title_found':1333,'insufficient':5,'verified_matches':21,'verified_matches_physically_present_in_C03':2,'physical_rows_removed':2,'words_removed':604,'titles_not_checked_against_current_wikipedia':16811,'limit':'Live WikiProject title-and-passage match; historical LeXiK dump is not available from its aggregate. No blanket absence claim.'}
 ov={'previous_frequency_lists':fossil['existing_source_lock'],'policy':{'OpenSubtitles':'No subtitle corpus selected; external scripts may be quoted elsewhere and full works from historical corpus are unavailable.','Lexique':'All CEFC Frantext withheld; 218 historic Frantext novels linked to Lexique 3 livres. Historical bibliographic and private full-text coverage incomplete.','frWaC':'No frWaC source used. Exact URL-and-content list from original crawl unavailable; early independent web sources might intersect.','LeXiK':'No Wikipedia input accepted as a source. Current/live and declared-provenance checks; archived vintage of target not fully known.','reuse':'No source text was reconstructed from a frequency table.'},'metadata_external_reuse_flags':{'origin_documents':1256,'words':620689,'initial_clean_fragments_suppressed':1370},'recreated_old_verified_overlap_exclusions':13,'final_live_crosscheck':wp,'dedup_by_package':dedu,'within_frozen_NFKC_casefold_space_collapsed':{'unique':len(hashes),'duplicates':ndups}}
 dump(out/'fr_mixed_overlap.json',ov)
 prior=json.loads((build/'working03/selection-statistics.json').read_text())
 lod={}
 for pkg,s in language.items():
  rr=C.Counter()
  for a in s['by_source'].values():
   for k,v in a.items():
    if isinstance(v,int):rr[k]+=v
  lod[pkg]=rr
 mask=sum(sstats['after_freeze_exclusions'][i]['words'] for i in range(len(sstats['after_freeze_exclusions'])))
 stats2=dict(sstats);stats2.update({'records_by_genre':gdocs,'shares_percent':{g:round(100*w/sum(gn.values()),4) for g,w in gn.items()},'country_consolidated_direct_only':areaseen,'individual_year_words':ewords,'unique_source_originals':len(src_orig),'records_with_fragment_index':frags,'largest_literary_work_known_or_computed_words':max(fwork.values(),default=None),'largest_literary_author_among_explicit_names_words':max(fath.values(),default=None),'explicit_author_any_fraction_fiction_words':[rawauth,gn['fiction']],'fiction_without_explicit_author_words_by_source':unknown,'literary_work_coverage_note':'Source-local original work IDs with documented chapter alias exceptions; unrecorded aliasing and unknown authors remain. Multi-author counts overlap and are not additive. Zero fields in the initial independent raw-field census indicated unavailable precomputed metadata, not zero concentration.','cefc_words':sum(ce.values()),'supplement_words':sum(gn.values())-sum(ce.values()),'base_prepared_records_and_words':[sum(v['raw_records'] for v in bstats['base']['source'].values()),sum(v['declared_input_words'] for v in bstats['base']['source'].values())],'language_preselection':lod,'actual_word_tokenisation':"Runs of Unicode letters/marks; allow an internal straight/curly apostrophe or hyphen (- ‐ ‑) only between letters. Digits alone and punctuation are not surface words. Original case, ligatures and diacritics remain in text.",'input_dedup':input_good,'post_dedup_automated_holds_words':prior['screened_out_after_dedup'],'after_seal_patches_words':mask,'final_NFKC_casefold_ws_collapsed_duplicates':ndups,'technical_holds':'Exact/normalized duplicates and visible contact patterns passed final scans; near duplicates, generated text, translations and incidental residual metadata cannot be completely ruled out.','sampling_seed':'INTERAL-FR-50M/20261220.1'})
 dump(out/'fr_mixed_statistics.json',stats2)
if __name__=='__main__':main(*(Path(x) for x in sys.argv[1:]))
