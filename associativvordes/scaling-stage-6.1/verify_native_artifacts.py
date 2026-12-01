#!/usr/bin/env python3
"""Recheck real, immutable hosted artifacts and the literal F calculations.
Does not certify unreviewed linguistic proposals or emulate missing sources.
"""
import argparse,hashlib,json,sqlite3,tempfile,time,zipfile,unicodedata
from collections import Counter
from pathlib import Path
from integrate_experiment import ART,PIN,verify_F,sha
NATIVE=(15479381145,'08dca8141470d76f45c09aa6e9bc94a20d31e242aa6bcfc8bcabfc7a88e08a03')
GRAPH=(15477339867,'69f7dbc1173ecbcdd2024bd314b0697d9b3205b910852a9b3989fb30bbf91649')
def run(archives):
 start=time.monotonic()
 def artifact(pair):
  p=archives/f'github-actions-artifact-{pair[0]}.zip';assert sha(p)==pair[1];return p
 with tempfile.TemporaryDirectory() as td:
  root=Path(td)
  for pair,filename,key in ((NATIVE,'anchors.sqlite','native'),(GRAPH,'graph.sqlite','graph')):
   with zipfile.ZipFile(artifact(pair)) as z:z.extract(filename,root)
   assert sha(root/filename)==PIN[key]
  n=sqlite3.connect(root/'anchors.sqlite');g=sqlite3.connect(root/'graph.sqlite')
  for d in (n,g):assert d.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
  assert n.execute('SELECT count(*) FROM anchor').fetchone()[0]==219619
  assert n.execute('SELECT count(*) FROM completed').fetchone()[0]==2197
  anchors=[r[0] for r in n.execute('SELECT id FROM anchor ORDER BY priority,id')];assert set(anchors[:2197])=={r[0] for r in n.execute('SELECT anchor FROM completed')}
  assert hashlib.sha256('\n'.join(anchors[:2197]).encode()).hexdigest()=='2a237ef5206e90e96e0b8be6124261a6c7db4914a90fd8d5c1b27c5f9965e6c0'
  rows={(a,i):(l,w,gl,s) for a,i,l,w,gl,s in n.execute('SELECT * FROM candidate')};assert len(rows)==9442
  assert n.execute('SELECT count(*) FROM evidence').fetchone()[0]==15041
  assert g.execute('SELECT count(*) FROM candidate').fetchone()[0]==201656
  assert g.execute('SELECT count(*) FROM evidence').fetchone()[0]==41072
  vasmer=list(g.execute('SELECT anchor,native_id,article FROM vasmer_link'));assert len(vasmer)==66 and all((a,i) in rows for a,i,_ in vasmer)
  assert g.execute('SELECT count(*) FROM vasmer_article').fetchone()[0]==63
  seen=set();sources={};capture=0;oracle=0;profiles=0;observations=0
  for l,pair in sorted(ART.items()):
   with zipfile.ZipFile(artifact(pair)) as z:
    if l=='ru_projection':
     receipt=json.loads(z.read('report.json'));name='ru-projected-frequency.jsonl';pin=receipt['sha256'];sr=[(x['sourceId'],x['sha256'],x['records']) for x in receipt['receipts']];lang='ru'
    else:
     receipt=json.loads(z.read(l+'-receipt.json'));name=l+'-native-frequency.jsonl';pin=receipt['nativeFrequencySHA256'];lang=l;sr=[(x['id'],x['sha256'],x['records']) for x in receipt['sourceReceipts']];assert all(x['availability']=='verified' for x in receipt['sourceReceipts']);assert receipt['oracleEquivalent'] is True;oracle+=receipt['oracleWords']
     h=hashlib.sha256();counts=Counter();pairs=set()
     with z.open(l+'.jsonl') as f:
      for line in f:
       h.update(line);q,w,mask=json.loads(line);assert q in receipt['counts'] and isinstance(w,str) and w and w==unicodedata.normalize('NFC',w);assert isinstance(mask,int) and 1<=mask<=7;assert (q,w) not in pairs;pairs.add((q,w));counts[q]+=1
     assert h.hexdigest()==receipt['sha256'];assert all(counts[q]==r['union'] for q,r in receipt['counts'].items());capture+=len(pairs);del pairs
    expected={x[0]:x[1] for x in sr}
    for sid,sp,records in sr:
     if sid in sources:assert sources[sid]==(sp,records)
     sources[sid]=(sp,records)
    raw=z.read(name);assert hashlib.sha256(raw).hexdigest()==pin
    for line in raw.splitlines():
     r=json.loads(line);a,i=r['anchor'],r['native_id'];key=(l,a,i);assert key not in seen;seen.add(key);assert r['language']==lang and rows[a,i]==(lang,r['form'],r['gloss'],r['source_line']);assert r['membership']=='not_assessed' and r['A'] is None and r['P'] is None
     verify_F(r);profiles+=1;observations+=len(r['observations']);assert {o['sourceId']:o['sourceSHA256'] for o in r['observations']}==expected
  assert profiles==9825 and observations==38742 and capture==2680490 and oracle==5126
  assert len(sources)==23 and sum(r[1] for r in sources.values())==8250110
  assert all((l,a,i) in seen for (a,i),(l,*_) in rows.items())
  n.close();g.close()
 result={'native_units':219619,'selected':2197,'candidates':9442,'source_profiles':profiles,'source_observations':observations,'approved_frequency_sources':len(sources),'frequency_source_records':sum(r[1] for r in sources.values()),'capture_pairs_verified':capture,'frozen_oracle_words':oracle,'vasmer_links':len(vasmer),'membership_certified':False,'seconds':time.monotonic()-start};print(json.dumps(result,sort_keys=True));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('archives',type=Path);a=p.parse_args();run(a.archives)
