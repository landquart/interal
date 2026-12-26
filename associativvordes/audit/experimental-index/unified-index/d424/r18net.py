from pathlib import Path
import sqlite3,csv,collections,json
A=Path('auxiliary');db=sqlite3.connect('file:auxiliary/r18-formal-private.sqlite?mode=ro',uri=True);rank=collections.defaultdict(set);allnames=collections.defaultdict(set);p=A/'r17-Demonette-relations-local.csv'
for r in csv.DictReader(p.open(),delimiter='\t'):
 for j in '12':allnames[r['graph_'+j]].add(r['lid_'+j])
 if r['orientation']=='des2as' and r['complexite']=='simple':rank[r['graph_1']].add(r['graph_2'])
mp={}
for i,r in enumerate(csv.reader(open(A/'research13/morphynet/fra/fra.derivational.v1.tsv'),delimiter='\t'),1):
 if len(r)>=4:mp[i]=(r[1],r[0])
res=collections.Counter();tot=0
for p,ix,old in db.execute('select shard,source_row,in_uder from morphynet'):
 l=p.split('/')[1];dem=False
 if l=='fr':
  ch,pa=mp[ix];dem=pa in rank[ch] and len(allnames[pa])==len(allnames[ch])==1;res['fr_with_v2']+=dem;res['fr_v2_not_v1']+=dem and not old
 if l=='es':old=True
 if old or dem:continue
 res['new_vs_r17_'+l]+=1;tot+=1
res['new_vs_r17_total']=tot;print(res);(A/'r18-incremental.json').write_text(json.dumps(res))
