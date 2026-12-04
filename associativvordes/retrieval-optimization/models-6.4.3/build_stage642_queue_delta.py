"""Build a frozen, exact-archive-scope review packet from documentary source capture.
No automatic verdict is inferred from matches. Each decision is explicitly enumerated.
"""
import argparse, base64, collections, gzip, hashlib, json, pathlib

def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def filehash(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def rows(p):return [json.loads(l) for l in gzip.open(p,'rt')]
ANCHORS={
 'puritan':([12892,12924,12937,12966], 'Latin purus → puritas → Puritan/puritain/puritano and documented national derivatives'),
 'expedition':([12899,12900,12933,12960,12975], 'Latin pes, pedis → expedire → expeditio and its documented derivatives; the carrier ped is retained'),
 'region':([12894,12911,12939,12968], 'Latin regere/regō → regio → regionalis and national region derivatives'),
 'royal':([12896,12914,12919,12970], 'Latin rex, regis → regalis/regalia or regicidium; oblique stem reg'),
 'regent':([12903,12915,12916,12931,12972], 'Latin regere → regens, regentis → regentia, national regent forms and their derivatives'),
 'regimen':([12901,12917,12929,12944,12973], 'Latin regere → regimen → documented national regime; Russian ж boundary considered separately'),
 'regiment':([12918,12930,12945,12959,12974], 'Latin regere → regimentum → national military noun'),
 'companion':([12981,12984,13002,13022,13025,13048,13074,13075,13078], 'Latin cum/com + panis → companio/compania → documented Old French, Romance and borrowed national forms'),
 'bread':([12987,12995,13013,13017,13020,13032,13063,13064,13066,13072], 'Latin panis → national bread stem, panarium/panificare/apanare or bread-related derivations, with documented immediate base in each record'),
 'panini':([12990,13018,13044,13058], 'Italian pane → panino (plural panini) → national lexicalized sandwich noun; Italian inflection not a separate lexeme'),
 'panettone':([12991,12999,13060], 'Lombard pan → panaton → Italian panettone → national loan'),
 'carnal':([13082,13094,13106,13116,13117,13118,13122,13126,13143,13145], 'Latin caro, carnis → carnalis/carnalitas, carnaticum, carnatio, carnarium or carnifex, with the specific national derivative documented per row'),
 'incarnate':([13088,13089,13092,13099,13110,13131,13148,13150,13156,13158], 'Latin caro, carnis → incarnare/incarnatio → specific national incarnate/reincarnate or flesh-colour derivatives'),
 'carnival':([13093,13096,13114,13129,13141,13154], 'Latin carnem + levare → medieval carnelevare/car­nelevarium → Italian carnevale → national carnival forms; alternatives retained in source record'),
 'carnitine':([13095,13105,13160], 'German Carnitin scientific coinage based on Latin carn-; exact biochemical term in each national language'),
 'carnivore':([13104,13109,13125], 'Latin carnivorus (caro/carnis + vorare) or carnacea/Occitan carnassier, exact meat-eating reading'),
 'renal':([13191,13192,13193,13201,13202,13206,13207,13215,13216,13217,13224,13226,13234,13235], 'Latin ren, renis → renalis/renal, ad + renal → adrenaline/adreno-, with national derivation individually documented'),
 'renin':([13200,13213,13222,13233], 'Latin ren, renis → international scientific renin/renina; exact renal enzyme, not rennin')}

def build(queue, source, receipt, editorial, supplements, out):
 q={x['archived_scope']:x for x in rows(queue) if x['status']=='pending_current_admissibility'}
 r=json.loads(pathlib.Path(receipt).read_text()); raw=gzip.decompress(pathlib.Path(source).read_bytes());assert hashlib.sha256(raw).hexdigest()==r['sha256'];assert filehash(queue)==r['queue_sha256']
 cap=list(map(json.loads,raw.splitlines())); assert len(cap)==r['records']; assert r['word_count']==len(q)
 # Verify every captured source response and every claimed exact article against original bytes once.
 for c in cap:
  if 'raw_base64' not in c:continue
  b=base64.b64decode(c['raw_base64']);assert hashlib.sha256(b).hexdigest()==c['sha256']
  lines=b.splitlines()
  for a in c.get('articles',[]):
   line=lines[a['line']-1];assert hashlib.sha256(line).hexdigest()==a['raw_sha256'];assert json.loads(line)==a['article'];assert (a['article']['lang_code'],a['article']['word'])==(c['language'],c['word'])
 sup=json.loads(pathlib.Path(supplements).read_text()); result=[];seen=set()
 for l in pathlib.Path(editorial).read_text().splitlines():
  if not l or l.startswith('#'):continue
  i,ls,branch,carrier,v,note=l.split('|',5); mid='et11:membership:'+i; x=q[mid];assert mid not in seen;seen.add(mid); assert v in ('admit','hold')
  locs=[]
  for s in ls.split(';'):
   if s=='-':continue
   if s.startswith('P'):
    j=int(s[1:]);c=cap[j-1];assert c['kind']=='publisher';assert (c['language'],c['word'])==(x['language'],x['word']);assert 'raw_base64' in c
    locs.append(dict(capture_row=j,kind='publisher',url=c['final_url'],response_sha256=c['sha256'],entry_locator=x['word']+' entry; exact sense/formation described in editorial finding'))
   else:
    j,line,slot=map(int,s.split(':'));c=cap[j-1];assert (c['language'],c['word'])==(x['language'],x['word']);a=next(a for a in c['articles'] if a['line']==line);sense=a['article']['senses'][slot];locs.append(dict(capture_row=j,kind=c['kind'],url=c['final_url'],response_sha256=c['sha256'],line=line,raw_sha256=a['raw_sha256'],slot=slot,pos=a['article']['pos'],sense_sha256=digest(sense),etymology_sha256=digest(a['article'].get('etymology_text') or a['article'].get('etymology_texts'))))
  assert v=='hold' or locs
  # Publisher-only evidence has explicit noun POS for two reviewed German entries. ASALE confirms adjective independently of participial entries.
  pos='adj' if i=='13043' else next((a['pos'] for a in locs if 'pos' in a),'noun' if i in ('12932','13098') else None)
  assert v=='hold' or pos
  anchors,route=ANCHORS[branch];result.append(dict(archived_scope=mid,archive_group=x['archive_group'],family=x['family'],language=x['language'],word=x['word'],lexeme_id=x['lexeme'],sense_id=x['sense'],original_registry_row=x['original_registry_row'],pos=pos,verdict=v,carrier=carrier,branch=branch,branch_route=route,branch_anchor_scopes=['et11:membership:'+str(j) for j in anchors],finding=note,source_loci=locs,supplemental_documentary_notes=sup.get(i,[]),capture_sha256=r['sha256'],model_state='unassessed',frequency_state='unassessed',production=False))
 assert seen==set(q); assert all(set(a['branch_anchor_scopes'])<=seen for a in result)
 data=''.join(canon(x)+'\n' for x in sorted(result,key=lambda x:x['archived_scope'])).encode();out=pathlib.Path(out);out.mkdir(exist_ok=True,parents=True);(out/'stage642-queue-review.jsonl.gz').write_bytes(gzip.compress(data,mtime=0))
 rec=dict(schema='stage642-queue-review/1',source_capture=r,source_capture_artifact_sha256='3ab115d37a2a041028c98e25ea412b0a98f21fa6bb3b8a8a2aa0dd4551c1cceb',source_capture_artifact_id=15828918146,source_capture_run=47312652023,source_lock={'queue':filehash(queue),'editorial':filehash(editorial),'supplements':filehash(supplements),'review':filehash(out/'stage642-queue-review.jsonl.gz')},review_uncompressed_sha256=hashlib.sha256(data).hexdigest(),review_count=len(result),verdicts=dict(collections.Counter(x['verdict'] for x in result)),language_counts=dict(collections.Counter(x['language'] for x in result if x['verdict']=='admit')),family_counts=dict(collections.Counter(x['family'] for x in result if x['verdict']=='admit')),protected_labels_accessed=False,production_changed=False,global_canonical_ids_assigned=False,frequency_or_models_assigned=False,complete=False)
 (out/'stage642-queue-review-receipt.json').write_text(json.dumps(rec,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(rec,ensure_ascii=False,indent=2));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--queue',required=True);p.add_argument('--source',required=True);p.add_argument('--receipt',required=True);p.add_argument('--editorial',required=True);p.add_argument('--supplements',required=True);p.add_argument('--out',required=True);a=p.parse_args();build(a.queue,a.source,a.receipt,a.editorial,a.supplements,a.out)
