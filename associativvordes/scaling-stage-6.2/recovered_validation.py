#!/usr/bin/env python3
"""Reconcile recovered INTERNAL review documents; evaluate frozen spelling retrieval.
No tuning, no canonical-sense alignment, no independent test or membership metrics.
The 28-family query/candidate frame was fixed before these measurements.
"""
import collections,hashlib,json,sqlite3,sys,time,unicodedata,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
PASS2='9b6c45c8a44c174a7182d50e087d4d5903ce1e6534ebe1eca7ca29df44b442fd'
FINAL='23414dc8fa566b9798b46eea3b25de87d580dd6ce7bb59a6bb0c3711429a6ee2'
CAPTURE={'de':'a8e6cda489d9c62d4851fa709d66fcaaccb26cb6dff45b830bbf86e31194966a','en':'a248c19aa46f77dc06fadfbc057fc1203c384a6416a1264d5722d52f1540a0f8','es':'dd669127512a39709d7dfa8ef63b28195f894edd88367d45dc9ad492f02a2526','fr':'3923771384e92b281d560e77a942e20fc95a395170adbfff468bdba077635861','it':'fa62eccffc0038957247563a276f015b962777b1822bd84f454715ff51546624','ru':'b79d3e3842b3f28b4dba80be654bab09bac25c946c73fb1f03fd13e21fa36c32'}
INDEX='ac8d5471abca6c639a27e03ea9fe4724ae713c90cb13782a2dff28a8e2b10964'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
 if not b:raise ValueError(m)
def norm(s):return unicodedata.normalize('NFC',s).lower()
def rows(z,name):
 r=ET.fromstring(z.read('customXml/'+name+'.xml'));v=[json.loads(c.text) for c in r];check(len(v)==len({x['candidate_id'] for x in v}),'duplicate ID');check(all(c.get('id')==x['candidate_id'] and int(c.get('number'))==x['row_number'] for c,x in zip(r,v)),'XML locator');return r.attrib,v

def run(root,stage,out):
 start=time.monotonic();out.mkdir(exist_ok=True,parents=True)
 p=stage/'validation-recovery';p2=p/'Interal_validation_review_pass2.docx';fin=p/'Interal_validation_review_final.docx';check(sha(p2)==PASS2 and sha(fin)==FINAL,'review pins')
 with zipfile.ZipFile(p2) as z,zipfile.ZipFile(fin) as zf:
  attr,frame=rows(z,'interalValidation');a2,dec2=rows(z,'interalValidationPass2');a3,dec3=rows(zf,'interalValidationPass3');a4,dec4=rows(zf,'interalValidationPass4')
 check(a2['status']=='working_proposals_not_independent_gold' and a3['source_sha256']==PASS2,'review history')
 check(len(frame)==2569 and len(dec2)==833 and len(dec3)==97 and len(dec4)==90,'review counts')
 def scope(r):return tuple(r[k] for k in ('candidate_id','row_number','family_id','language','spelling'))
 orig={x['candidate_id']:x for x in frame};d2={x['candidate_id']:x for x in dec2};d3={x['candidate_id']:x for x in dec3};d4={x['candidate_id']:x for x in dec4}
 for x in dec2+dec3+dec4:check(scope(x)==scope(orig[x['candidate_id']]) and x['scientific_label'] is None,'review scope or gold contamination')
 check(set(d3)=={i for i,x in d2.items() if x['proposed_membership']=='uncertain'} and set(d4)<=set(d3),'pass3/4 scope')
 status={i:x['proposed_membership'] for i,x in d2.items()};status.update({i:x['working_status'] for i,x in d4.items()});check(collections.Counter(status.values())=={'yes':421,'no':382,'linked_only':23,'uncertain':7},'final counts')
 # Build only carrier keys and source-defined anchor mappings, separately from decisions.
 carrier={x['candidate_id']:(x['family_id']+'/'+x['language'],norm(x['spelling'])) for x in frame};check(len(carrier)==2569,'candidate identity')
 keyset=set(carrier.values());anchors=collections.defaultdict(set)
 for x in frame:
  for g in x['graph']:anchors[g['anchor_id']].add(x['family_id'])
 check(len(anchors)==92 and len({x['family_id'] for x in frame})==28,'original frame')
 formal=set();captured=0;query_pins=set()
 for l,pin in CAPTURE.items():
  file=root/('stage62-validation-'+('ru-cross' if l=='ru' else l)+'.zip');check(sha(file)==pin,'capture pin '+l)
  with zipfile.ZipFile(file) as z:
   receipt=json.loads(z.read(l+'-receipt.json'));b=z.read(l+'.jsonl');check(hashlib.sha256(b).hexdigest()==receipt['sha256'] and receipt['membershipClaims']==0 and not receipt['independentTestUsed'],'capture identity');query_pins.add(receipt['workloadSHA256'])
   count=collections.Counter()
   for line in b.splitlines():
    q,w,mask=json.loads(line);check(q.endswith('/'+l) and mask in (1,2,3),'capture row');count[q]+=1;k=(q,norm(w));
    if k in keyset:formal.add(k)
   check(dict(count)=={k:v['union'] for k,v in receipt['counts'].items() if v['union']},'capture counts');captured+=sum(count.values())
 check(captured==988026 and len(query_pins)==1,'frozen query count')
 five=stage/'final-index'/'experimental-proposal-index.sqlite';check(sha(five)==INDEX,'five pin');one=stage/'native'/'one'/'anchors.sqlite';one_support=stage/'support-one';check(sha(one)=='f1b58c4d74561eadf8128a7f86b9a4dbf09ff110ab334724c16bb633e0b0b104','one pin')
 support_pins={'ru':'b9f7be81df048251abee4a994ba0dac21455c2dc91bf43ddc203cd8bbeb20571','de':'79e77c3a70bf15f6afdee68f882585c2364c40cce1cc2ec6dc5ad8f737ac642c'}
 for ed,pin in support_pins.items():check(sha(one_support/('wiki-'+ed+'.sqlite'))==pin,'support pin')
 with sqlite3.connect(f'file:{one}?mode=ro',uri=True) as db:
  one_selected={a for a, in db.execute('select anchor from completed')};one_rows=db.execute('select anchor,native_id,language,form from candidate').fetchall()
 with sqlite3.connect(f'file:{five}?mode=ro',uri=True) as db:
  five_selected={a for a, in db.execute('select anchor from native_completed')};five_rows=db.execute('select anchor,native_id,language,form from native_candidate').fetchall()
  extra5=db.execute("select s.unit,s.source_id,a.language,a.word from ru_link l join scope_candidate s on s.id=l.candidate join ru_article a on a.line=l.line where s.channel='etymdb' union select s.unit,s.source_id,a.language,a.word from de_link l join scope_candidate s on s.id=l.candidate join de_article a on a.line=l.line where s.channel='etymdb'").fetchall()
 check(len(one_selected)==2197 and len(five_selected)==10981 and one_selected<=five_selected,'nested anchor scope');check(set(one_rows)<=set(five_rows),'candidate prefix')
 def collect(rs,extra):
  hits=set()
  for a,i,l,w in rs+extra:
   for f in anchors.get(a,()):
    k=(f+'/'+l,norm(w))
    if k in keyset:hits.add(k)
  return hits
 # Dictionary links are carrier proposals, not same-sense identity. The 1% replay already has
 # source-native Cyrillic spelling matches; read exact source locators, not guessed transliterations.
 extra1=[]
 for ed in ('ru','de'):
  with sqlite3.connect(f'file:{one_support}/wiki-{ed}.sqlite?mode=ro',uri=True) as db:
   for c,l,w in db.execute('select l.candidate,a.language,a.word from link l join article a on l.line=a.line'):
    if c.startswith('E:'):
     _,anchor,i=c.split(':');extra1.append((anchor,i,l,w))
 onehits=collect(one_rows,extra1);fivehits=collect(five_rows,[(a[2:],i,l,w) for a,i,l,w in extra5]);check(onehits<=fivehits,'carrier regression')
 # Separately measure source route categories. No thresholds selected using review labels.
 routefile=out.parent/'relation-out'/'relation-context.sqlite';check(sha(routefile)=='07cfb3493e00cd9aca758b1c68dd25484b6ab2ab864152cb765f6d693d4afa6c','route pin')
 with sqlite3.connect(f'file:{routefile}?mode=ro',uri=True) as db:route_map={(a,i):r for a,i,r in db.execute('select anchor,native_id,route_status from candidate_path')}
 route_hits=collections.defaultdict(set)
 for a,i,l,w in five_rows+[(a[2:],i,l,w) for a,i,l,w in extra5]:
  for f in anchors.get(a,()):
   k=(f+'/'+l,norm(w))
   if k in keyset:route_hits[route_map[a,i]].add(k)
 check(set().union(*route_hits.values())==fivehits,'route diagnostics coverage')
 # All prediction keys have been derived without reading membership verdicts into the search.
 # Only now aggregate archival, provisional review statuses.
 versions={'frozen_stage55_formal_cross_script':formal,'same_frozen_plus_one_percent_anchor_proposals':formal|onehits,'same_frozen_plus_five_percent_anchor_proposals':formal|fivehits,'one_percent_anchor_proposals_only':onehits,'five_percent_anchor_proposals_only':fivehits}
 selected_families={f for a in five_selected for f in anchors.get(a,())};selected_one_families={f for a in one_selected for f in anchors.get(a,())}
 def evaluate(ids,hits):
  counts={s:{'total':0,'retrieved':0} for s in ('yes','no','linked_only','uncertain','unreviewed')}
  for i in ids:
   s=status.get(i,'unreviewed');counts[s]['total']+=1;counts[s]['retrieved']+=carrier[i] in hits
  return counts
 reviewed=list(status);groups={}
 for name,hits in versions.items():
  groups[name]={'reviewed833_including_unresolved':evaluate(reviewed,hits),'by_language':{l:evaluate([i for i in reviewed if orig[i]['language']==l],hits) for l in CAPTURE},'by_family':{f:evaluate([i for i in reviewed if orig[i]['family_id']==f],hits) for f in sorted({orig[i]['family_id'] for i in reviewed})},'comparable_selected_families_at_5pct':evaluate([i for i in reviewed if orig[i]['family_id'] in selected_families],hits),'all_original_2569':evaluate(orig,hits)}
 # Preserve final scope decisions as a private local ledger. Do not publish row-level labels in repository.
 ledger=[]
 for i in sorted(status):ledger.append({'scope':dict(zip(('candidate_id','row_number','family_id','language','spelling'),scope(d2[i]))),'status':status[i],'pass2':d2[i],'pass3':d3.get(i),'pass4':d4.get(i),'scientific_label':None,'retrieval':{n:carrier[i] in h for n,h in versions.items()}})
 raw=(canon({'schema':'stage62-recovered-internal-review-ledger/1','reviewPins':[PASS2,FINAL],'rows':ledger})+'\n').encode();(out/'private-review-ledger.json').write_bytes(raw)
 r={'schema':'stage62-recovered-internal-review-diagnostic/1','sourcePins':{'pass2':PASS2,'final':FINAL,'capture':CAPTURE,'index5':INDEX,'index1':sha(one)},'frameCounts':{'candidates':2569,'foldedCarrierKeys':len(keyset),'caseCollisions':2569-len(keyset),'families':28,'anchorIds':92,'archivalReviewed':833,'activeReviewed':826,'statuses':dict(collections.Counter(status.values())),'typedIndependentLabels':0},'evidenceTiersPass2':dict(collections.Counter(x['evidence_tier'] for x in dec2)),'frozenCapturePairs':captured,'onePercentKnownAnchors':len(one_selected&anchors.keys()),'fivePercentKnownAnchors':len(five_selected&anchors.keys()),'onePercentFamilies':sorted(selected_one_families),'fivePercentFamilies':sorted(selected_families),'metrics':groups,'routeDiagnosticByReviewStatus':{r:evaluate(reviewed,h) for r,h in sorted(route_hits.items())},'supportOnePins':support_pins,'privateLedgerSHA256':hashlib.sha256(raw).hexdigest(),'limitations':['Archived provisional internal decisions; not independent labels. Some reviews lack exact attestation and canonical reading alignment.','Known anchor mapping comes from prior validation discovery frame, not an exhaustive normative mapping. Only five validation families have sampled anchors at 5%; no general quality inference.','Retrieval of a rejected spelling is not a false confirmed membership. No membership precision/recall/F1 claimed.','No algorithm trained or tuned on these decisions; no production change.'],'scientificAcceptance':False,'seconds':time.monotonic()-start}
 (out/'report.json').write_text(canon(r)+'\n');print(canon({k:v for k,v in r.items() if k!='metrics'}));print(canon({k:v['reviewed833_including_unresolved'] for k,v in groups.items()}))
if __name__=='__main__':run(*map(Path,sys.argv[1:4]))
