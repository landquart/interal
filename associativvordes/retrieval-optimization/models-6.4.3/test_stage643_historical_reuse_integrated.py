import base64,gzip,hashlib,json,unittest
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED
HERE=Path(__file__).parent
PACKETS=(('stage643-historical-reuse-integrated-models.json','b6579a7fb33fdfeba2af1e1d72ab92bfd20539fd771d59d562498fb3090ccbbc',32),('stage643-historical-priority-integrated-models.json','1f5ba6eea1d6a13f34e4be01ebb107ad4e5092759ff308d5e1eac81fbabfe8bb',16))
class HistoricalIntegration(unittest.TestCase):
 def test_packets(self):
  all_ids=set()
  for name,pin,count in PACKETS:
   raw=gzip.decompress(base64.b64decode((HERE/(name+'.gz.b64.txt')).read_text()));self.assertEqual(hashlib.sha256(raw).hexdigest(),pin);p=json.loads(raw);rows=p['records'];ids={r['scope'] for r in rows}
   self.assertEqual(ids,APPROVED[pin]);self.assertEqual(len(ids),len(rows));self.assertEqual(len(rows),count);self.assertFalse(ids&all_ids);all_ids.update(ids)
   self.assertEqual(p['original_base_sha256'],'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1')
   for k in ('production_changed','membership_changed','frequency_changed','global_representative_certified','applied_to_experimental_registry'):self.assertFalse(p[k])
   for r in rows:
    self.assertTrue(r['development_only']);self.assertIsNone(r['frequency_F']);self.assertEqual(r['authority'],'exact_confirmed_archive_scope');self.assertNotEqual(r['role'],'base');self.assertTrue(r['source']['target_evidence']);self.assertTrue(r['documented_model'].startswith('stage643:model:'+r['family'].split(':')[-1]+':'+r['language']+':'));self.assertTrue(r['source']['owner_final_national_model_unchanged'])
    s=r['source'];pn,pp=s['parent_packet_pin'];b=(HERE/pn).read_bytes()
    if pn.endswith('.gz'):b=gzip.decompress(b);parents=list(map(json.loads,b.splitlines()))
    else:parents=json.loads(b)['records']
    self.assertEqual(hashlib.sha256(b).hexdigest(),pp);parent=next(x for x in parents if x['scope']==s['parent_scope'])
    for k in ('documented_model','documented_first_component','family','language'):self.assertEqual(parent[k],r[k])
    self.assertEqual(parent['word'],s['parent_word'])
  self.assertEqual(len(all_ids),48)
 def test_final_state(self):
  raw=gzip.decompress(base64.b64decode((HERE/'stage643-historical-final-state.json.gz.b64.txt').read_text()))
  self.assertEqual(hashlib.sha256(raw).hexdigest(),'b4626a322ddc546161eb686ef2a87ecfa8231aa1ef42cce4f4cb893e86dc87ff')
  d=json.loads(raw);self.assertFalse(d['production_changed']);self.assertFalse(d['exhaustive_historical_research_complete'])
  self.assertEqual(d['delta']['exact_bindings_added'],48);self.assertEqual(d['delta']['formation_to_frequency'],19)
  self.assertEqual(len(d['active_route_to_scope_links']),d['queue']['active_routes'])
  self.assertEqual(sum(d['queue']['active_route_states'].values()),d['queue']['active_routes'])
  self.assertEqual(len(d['priorities']['all_comparisons']),19)
 def test_closeout_packet(self):
  pin='b72b6be36e6a0b3d298c99314c47670585750d61397859e134f813ba6cb77c50'
  raw=gzip.decompress(base64.b64decode((HERE/'stage643-historical-closeout-models.json.gz.b64.txt').read_text()))
  self.assertEqual(hashlib.sha256(raw).hexdigest(),pin);p=json.loads(raw);rows=p['records'];ids={r['scope'] for r in rows}
  self.assertEqual(len(ids),len(rows));self.assertEqual(len(rows),100);self.assertEqual(ids,APPROVED[pin]);self.assertEqual(p['bindings'],100)
  for _,prior_pin,_ in PACKETS:self.assertFalse(ids&APPROVED[prior_pin])
  self.assertEqual(p['original_base_sha256'],'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1')
  for k in ('production_changed','membership_changed','frequency_changed','global_representative_certified','applied_to_experimental_registry'):self.assertFalse(p[k])
  cache={}
  for r in rows:
   self.assertTrue(r['development_only']);self.assertIsNone(r['frequency_F']);self.assertEqual(r['authority'],'exact_confirmed_archive_scope');self.assertEqual(r['base_status'],'derivative_working_only');self.assertNotEqual(r['role'],'base')
   self.assertTrue(r['documented_model'].startswith('stage643:model:'+r['family'].split(':')[-1]+':'+r['language']+':'));self.assertTrue(r['documented_first_component']);s=r['source'];self.assertTrue(s['target_evidence']);self.assertTrue(s['owner_final_national_model_unchanged']);self.assertTrue(s['source_edition_approval_not_inferred'])
   w=s['historical_witness']
   if not w:continue
   name=w['packet']
   if name not in cache:
    f=HERE/name
    if f.exists():b=f.read_bytes();b=gzip.decompress(b) if name.endswith('.gz') else b
    else:b=gzip.decompress(base64.b64decode((HERE/(name+'.gz.b64.txt')).read_text()))
    previous=list(map(json.loads,b.splitlines())) if name.endswith('.gz') else json.loads(b)['records']
    cache[name]=(hashlib.sha256(b).hexdigest(),{x['scope']:x for x in previous})
   h,index=cache[name];self.assertEqual(h,w['pin']);parent=index[w['scope']];self.assertEqual(parent['documented_model'],w['model']);self.assertEqual(parent['documented_first_component'],w['component']);self.assertEqual(parent['family'],r['family']);self.assertTrue(w['historical_fact_only'] or parent['language']==r['language'])
 def test_frozen_source_packet(self):
  pin='eba9c8fe0c49d4da63b8cc4a8f3dae6d3eac6814c108b01ac9cab986b588b23c'
  raw=gzip.decompress(base64.b64decode((HERE/'stage643-historical-frozen-source-models.json.gz.b64.txt').read_text()));self.assertEqual(hashlib.sha256(raw).hexdigest(),pin);p=json.loads(raw);rows=p['records'];ids={r['scope'] for r in rows}
  self.assertEqual(len(ids),len(rows));self.assertEqual(len(rows),437);self.assertEqual(ids,APPROVED[pin]);self.assertEqual(p['bindings'],437)
  for prior_pin in ('b6579a7fb33fdfeba2af1e1d72ab92bfd20539fd771d59d562498fb3090ccbbc','1f5ba6eea1d6a13f34e4be01ebb107ad4e5092759ff308d5e1eac81fbabfe8bb','b72b6be36e6a0b3d298c99314c47670585750d61397859e134f813ba6cb77c50'):self.assertFalse(ids&APPROVED[prior_pin])
  self.assertEqual(p['original_base_sha256'],'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1')
  for k in ('production_changed','membership_changed','frequency_changed','global_representative_certified','applied_to_experimental_registry'):self.assertFalse(p[k])
  pins={'en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c','es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'}
  cache={}
  for r in rows:
   self.assertTrue(r['development_only']);self.assertIsNone(r['frequency_F']);self.assertEqual(r['authority'],'exact_confirmed_archive_scope');self.assertEqual(r['base_status'],'derivative_working_only');self.assertNotEqual(r['role'],'base')
   self.assertTrue(r['documented_model'].startswith('stage643:model:'+r['family'].split(':')[-1]+':'+r['language']+':'));self.assertTrue(r['documented_first_component']);s=r['source'];self.assertTrue(s['owner_final_national_model_unchanged']);self.assertTrue(s['source_edition_approval_not_inferred'])
   for e in s['target_evidence']:
    self.assertEqual(e['source_sha256'],pins[e['edition']]);self.assertEqual(e['language'],r['language']);self.assertGreater(e['line'],0);self.assertEqual(len(e['raw_sha256']),64);self.assertIn(__import__('unicodedata').normalize('NFC',r['gloss'].strip()).casefold(),[__import__('unicodedata').normalize('NFC',g.strip()).casefold() for z in e['senses'] for g in z['glosses']]);self.assertTrue(e['etymology'])
   w=s['historical_witness'];name=w['packet']
   if name not in cache:
    f=HERE/name
    if f.exists():b=f.read_bytes();b=gzip.decompress(b) if name.endswith('.gz') else b
    else:b=gzip.decompress(base64.b64decode((HERE/(name+'.gz.b64.txt')).read_text()))
    previous=list(map(json.loads,b.splitlines())) if name.endswith('.gz') else json.loads(b)['records']
    cache[name]=(hashlib.sha256(b).hexdigest(),{x['scope']:x for x in previous})
   h,index=cache[name];self.assertEqual(h,w['pin']);parent=index[w['scope']];self.assertEqual(parent['documented_model'],w['model']);self.assertEqual(parent['documented_first_component'],w['component']);self.assertEqual(parent['family'],r['family']);self.assertEqual(r['documented_model'].split(':',4)[-1],w['model'].split(':',4)[-1]);self.assertEqual(r['documented_first_component'],w['component'])
 def test_directed_and_explicit_parent_packets(self):
  pins={'en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c','es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'}
  import unicodedata
  norm=lambda s:unicodedata.normalize('NFC',s.strip()).casefold()
  new=(('stage643-historical-directed-reviewed-models.json','0ce3a1e0fe59d4dab702e564c99ed643d5d33177abfb5fb787d9b86c00dd5bb0',109),('stage643-historical-explicit-parent-models.json','5f50b1bff14b99cb33f7bc020448828afa419ac76d8b4c983fb5119052d2ee66',39))
  cache={};all_ids=set();old='dd99cf50e59bb3e82a28bdf6a5ca4be1cf147241ec60d231b73148c97c6cb605';self.assertNotIn(old,APPROVED)
  for name,pin,count in new:
   raw=gzip.decompress(base64.b64decode((HERE/(name+'.gz.b64.txt')).read_text()));self.assertEqual(hashlib.sha256(raw).hexdigest(),pin);p=json.loads(raw);rows=p['records'];ids={r['scope'] for r in rows};self.assertEqual(len(ids),len(rows));self.assertEqual(count,len(ids));self.assertEqual(ids,APPROVED[pin]);self.assertEqual(p['bindings'],count);self.assertFalse(ids&all_ids);all_ids.update(ids)
   self.assertEqual(p['original_base_sha256'],'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1')
   for k in ('production_changed','membership_changed','frequency_changed','global_representative_certified','applied_to_experimental_registry'):self.assertFalse(p[k])
   for r in rows:
    self.assertTrue(r['development_only']);self.assertIsNone(r['frequency_F']);self.assertEqual(r['authority'],'exact_confirmed_archive_scope');self.assertEqual(r['base_status'],'derivative_working_only');self.assertNotEqual(r['role'],'base');s=r['source'];self.assertTrue(s['owner_final_national_model_unchanged']);self.assertTrue(s['source_edition_approval_not_inferred']);self.assertTrue(s['target_evidence'])
    for e in s['target_evidence']:
     self.assertEqual(e['source_sha256'],pins[e['edition']]);self.assertEqual(e['language'],r['language']);self.assertIn(norm(r['gloss']),[norm(g) for z in e['senses'] for g in z['glosses']]);self.assertGreater(e['line'],0);self.assertEqual(len(e['raw_sha256']),64)
    w=s['historical_witness'];pn=w['packet']
    if pn not in cache:
     f=HERE/pn
     if f.exists():b=f.read_bytes();b=gzip.decompress(b) if pn.endswith('.gz') else b
     else:b=gzip.decompress(base64.b64decode((HERE/(pn+'.gz.b64.txt')).read_text()))
     previous=list(map(json.loads,b.splitlines())) if pn.endswith('.gz') else json.loads(b)['records'];cache[pn]=(hashlib.sha256(b).hexdigest(),{x['scope']:x for x in previous})
    h,index=cache[pn];self.assertEqual(h,w['pin']);parent=index[w['scope']];self.assertEqual(parent['documented_model'],w['model']);self.assertEqual(parent['documented_first_component'],w['component']);self.assertEqual(parent['family'],r['family']);self.assertEqual(r['documented_model'].split(':',4)[-1],w['model'].split(':',4)[-1]);self.assertEqual(r['documented_first_component'],w['component'])
    if 'directed_path' in s:
     path=s['directed_path'];self.assertTrue(path);self.assertTrue(all(path[i]['donor']==path[i+1]['source'] for i in range(len(path)-1)));self.assertTrue(all(e['article']['source_sha256']==pins[e['article']['edition']] for e in path))
    else:
     self.assertEqual(s['explicit_parent']['scope'],w['scope']);self.assertEqual(parent['language'],r['language']);self.assertEqual(r['documented_model'],w['model']);self.assertTrue(s['compared_articles']);self.assertTrue(all(e['source_sha256']==pins[e['edition']] for e in s['compared_articles']))
  self.assertEqual(len(all_ids),148);self.assertFalse(all_ids&{f'et11:membership:{n}' for n in (828,10153,11855,466,1620,1725,1933,4394,10646,12297,1601,5592,7912,5591)})

import base64,gzip,hashlib,json,unittest,unicodedata
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED
HERE=Path(__file__).parent
class HistoricalRecoveryExtension(unittest.TestCase):
 def test_recovered_cache_packets(self):
  pins={'en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c','es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'}
  batches=(('pivot-reviewed','921fdc2b6ab9051f49a93f3b379a31a76b9e7a392339e865d52c975d7dd989ac',60),('iterative-parent','5fc900fe9287c2140767f55eaede2d02c1c29946d556b6041e96a350763db5ba',7),('direct-branch','1474a0d52de0f3cefca64629fd64a09bc273ef15b917dbe8e45a1c19ce709b0b',27),('priority-reuse','2f7cf0e4f21eff5d22e7314805115ee765ae777391281003762efb92d97e27a1',5))
  norm=lambda s:unicodedata.normalize('NFC',s.strip()).casefold();seen={};all_pins={x[1] for x in batches}
  for name,pin,count in batches:
   raw=gzip.decompress(base64.b64decode((HERE/('stage643-historical-'+name+'-models.json.gz.b64.txt')).read_text()));self.assertEqual(hashlib.sha256(raw).hexdigest(),pin);p=json.loads(raw);rows=p['records'];ids={r['scope'] for r in rows};self.assertEqual(len(ids),len(rows));self.assertEqual(len(ids),count);self.assertEqual(p['bindings'],count);self.assertEqual(ids,APPROVED[pin]);self.assertFalse(ids&seen.keys());self.assertEqual(p['original_base_sha256'],'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1')
   for k in ('production_changed','membership_changed','frequency_changed','global_representative_certified','applied_to_experimental_registry'):self.assertFalse(p[k])
   for r in rows:
    self.assertTrue(r['development_only']);self.assertIsNone(r['frequency_F']);self.assertEqual(r['authority'],'exact_confirmed_archive_scope');self.assertEqual(r['base_status'],'derivative_working_only');self.assertNotEqual(r['role'],'base');self.assertTrue(r['decision_reason']);s=r['source'];self.assertTrue(s['owner_final_national_model_unchanged']);self.assertTrue(s['source_edition_approval_not_inferred']);self.assertTrue(s['target_evidence']);self.assertTrue(r['documented_model'].startswith('stage643:model:'+r['family'].split(':')[-1]+':'+r['language']+':'))
    found=False
    for e in s['target_evidence']:
     a=e['article'];self.assertEqual(a['source_sha256'],pins[a['edition']]);self.assertEqual(a['language'],r['language']);self.assertGreater(a['line'],0);self.assertEqual(len(a['raw_sha256']),64);found|=any(norm(g)==norm(r['gloss']) for i in e['slots'] for g in a['senses'][i]['glosses'])
    self.assertTrue(found);w=s['historical_witness'];self.assertEqual(w['family'],r['family']);self.assertEqual(w['documented_model'].split(':',4)[-1],r['documented_model'].split(':',4)[-1]);self.assertEqual(w['documented_first_component'],r['documented_first_component'])
    if w['packet']=='same_packet_preceding_record' or w['pin'] in all_pins:
     parent=seen[w['scope']];self.assertEqual(parent['documented_model'],w['documented_model']);self.assertEqual(parent['sense'],w['sense'])
    else:self.assertEqual(len(w['pin']),64)
    seen[r['scope']]=r
  self.assertEqual(len(seen),99)

import base64,gzip,hashlib,json,unittest,unicodedata
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED

import base64,gzip,hashlib,json,unittest,unicodedata
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED

import base64,gzip,hashlib,json,unittest,unicodedata
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED

import base64,gzip,hashlib,json,unittest,unicodedata
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED

import base64,gzip,hashlib,json,unittest,unicodedata
from pathlib import Path
from load_stage643_reviewed_model_batches import APPROVED

class HistoricalCacheReuseRegression(unittest.TestCase):
 def test_new_source_pinned_packets(self):
  here=Path(__file__).parent
  packets=(('reading-alignment','84d0fb3f311f440bb11ef9c204b64737a63fb3b7d8d9b0896ed9f4393b906b1d',74),('contextual-priority','c53c82d0f963d690ba85709b24ebb56d9f7eaff919df4d5271341d83b2750e99',2),('shared-prefix','dc2232c5dfe0247e606ca7486e32c50a535473f053450268343be0e2210c4e63',96),('exact-route-reuse','839162bf9e6eb07919ceb84a26050180799f0c5b07013ee399941f80f63f1f08',15),('recovered-witness','3571fadabc0d8101c1caa978ba93c036349ab7c409016705ba43fb06ab2250a7',36),('expanded-pivot','5587303118606e8f3de3aa603d1baf6be5635b2e93658d4655f07276ee4bc9a1',17),('cross-language-route','b71e7ec4e1fff7c8363f6cbbe4472ddaf0e17d87091c301af9f27f6c9b3d2766',31),('independent-branch','4c6c6a695c9681fda83ad960752dc7825b0e07602db6f593e3a16e36e1d75b16',42),('shared-branch-resolution','a690dbf9c878f4b90d0c3e6911bc8d88d689f35cfcfd05a3f239b858e5a73247',29),('specific-branch-proof','d35e8e4d946af3ddc513e4788ac1e4a76249c72ceda02c98210574e23399b29e',37),('direct-compound-proof','519f3cf1bec3c8caedd8e6572a73eb017c441addbe83b5075e040620b2f620fb',22),('lexical-chain-proof','8b631eca9771c404b26c3725738951e29b6319e31be6873306cabe6aa9ebfcef',34),('final-shared-route','9b7e629b51a70124bdf8c377d4a24a885805212de2da4859e769bf9131c9d81e',15),('remaining-shared-proof','d4d4f698b05b6a8d2f5a18492974ca324600322687f513af859d22343d96efd9',18),('direct-native-pivot','899c48b23cc3d0e233bbf04f9310afd955184d2a3b53137d3543b218287cf08e',24),('source-adjudication','9d349f0158223156d96fe71ab39a363a60dc87828e06390897ee42b7190a255f',17),('final-pivot-recheck','b6df7952a7536e2097c61504d6a77175e8213b03f9ed0cf6e99c0e25a67e286f',20))
  pins={'en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c','es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'}
  norm=lambda s:unicodedata.normalize('NFC',s.strip()).casefold()
  seen=set();languages=set()
  for name,pin,count in packets:
   raw=gzip.decompress(base64.b64decode((here/f'stage643-historical-{name}-models.json.gz.b64.txt').read_text()));self.assertEqual(hashlib.sha256(raw).hexdigest(),pin);p=json.loads(raw);rows=p['records'];ids={r['scope'] for r in rows};self.assertEqual(ids,APPROVED[pin]);self.assertEqual(len(ids),len(rows));self.assertEqual(len(rows),count);self.assertEqual(p['bindings'],count);self.assertFalse(seen&ids);seen.update(ids);self.assertEqual(p['original_base_sha256'],'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1')
   for k in ('production_changed','membership_changed','frequency_changed','global_representative_certified','applied_to_experimental_registry'):self.assertFalse(p[k])
   for r in rows:
    s=r['source'];languages.add(r['language']);self.assertTrue(r['development_only']);self.assertIsNone(r['frequency_F']);self.assertEqual(r['authority'],'exact_confirmed_archive_scope');self.assertEqual(r['base_status'],'derivative_working_only');self.assertNotEqual(r['role'],'base');self.assertTrue(s['owner_final_national_model_unchanged']);self.assertTrue(s['source_edition_approval_not_inferred']);self.assertTrue(s['archive_formal_chain']);self.assertTrue(s['archive_source_refs']);self.assertTrue(r['decision_reason']);self.assertTrue(r['documented_model'].startswith('stage643:model:'+r['family'].split(':')[-1]+':'+r['language']+':'))
    if 'independent_historical_formation' in s:
     proof=s['independent_historical_formation'];self.assertNotIn('historical_witness',s);self.assertEqual(proof['branch'],r['documented_model'].split(':',4)[-1]);self.assertEqual(proof['first_component'],r['documented_first_component']);self.assertTrue(proof['historical_article_locators'] or proof.get('direct_formation_article_locators'));self.assertTrue(proof['reviewed_chain']);self.assertTrue(s['new_national_model']);self.assertTrue(s['historical_routes'])
    else:
     w=s['historical_witness'];self.assertEqual(w['family'],r['family']);self.assertEqual(w['documented_model'].split(':',4)[-1],r['documented_model'].split(':',4)[-1]);self.assertEqual(w['documented_first_component'],r['documented_first_component']);self.assertEqual(len(w['pin']),64)
    al=s['reading_alignment'];self.assertEqual(al['archived_gloss'],r['gloss']);self.assertTrue(al['reviewed_meaning']);self.assertTrue(al['not_automatic_translation']);self.assertTrue(s['target_evidence']);self.assertEqual(len(al['source_slots']),len(s['target_evidence']));found=False
    for ev,slot in zip(s['target_evidence'],al['source_slots']):
     a=ev['article'];self.assertEqual(a['source_sha256'],pins[a['edition']]);self.assertEqual(a['language'],r['language']);self.assertEqual(a['word'],r['word']);self.assertGreater(a['line'],0);self.assertEqual(len(a['raw_sha256']),64);self.assertTrue(a['etymology']);self.assertTrue(ev['slots'])
     for key in ('edition','line','raw_sha256'):self.assertEqual(slot[key],a[key])
     self.assertEqual(slot['slots'],ev['slots']);self.assertEqual(slot['glosses'],[a['senses'][i]['glosses'] for i in ev['slots']]);found|=any(norm(g)==norm(r['gloss']) for i in ev['slots'] for g in a['senses'][i]['glosses'])
    self.assertEqual(al['method'],'literal_exact_slot' if found else 'individually_reviewed_equivalent_reading')
    if name=='source-adjudication' and 'independent_historical_formation' in s:
     a=s['supplemental_editorial_adjudication'];self.assertTrue(a['references']);self.assertTrue(a['decision']);self.assertTrue(a['not_asserted'] or a.get('retained_alternatives'))
    if name=='direct-native-pivot':
     self.assertIn('direct_native_evidence_without_active_historical_route',s);self.assertTrue(s['historical_witness']);self.assertTrue(s['target_evidence'])
     if not s['direct_native_evidence_without_active_historical_route']:self.assertEqual(len(s['historical_route']),2);self.assertTrue(s['historical_articles'] or s['direct_formation_support_articles'])
     for a in s['historical_articles']+s['direct_formation_support_articles']:
      self.assertEqual(a['source_sha256'],pins[a['edition']]);self.assertEqual(len(a['raw_sha256']),64)
    if name in ('shared-prefix','exact-route-reuse','recovered-witness','cross-language-route','independent-branch','shared-branch-resolution','specific-branch-proof','direct-compound-proof','lexical-chain-proof','final-shared-route','remaining-shared-proof'):
     self.assertEqual(len(s['historical_route']),2);self.assertTrue(any(a['etymology'] for a in s['historical_articles']+s.get('direct_formation_support_articles',[])))
     for a in s['historical_articles']+s.get('direct_formation_support_articles',[]):
      self.assertEqual(a['source_sha256'],pins[a['edition']]);self.assertGreater(a['line'],0);self.assertEqual(len(a['raw_sha256']),64)
  self.assertEqual(len(seen),529);self.assertEqual(languages,set(pins))
