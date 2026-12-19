from sample import *
import sqlite3,re,math
from collections import Counter,defaultdict
def write(name,header,rows):
 with open(name+'.tsv','w') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(header.split());w.writerows(rows)
s={r['lemma']:r for r in table('stage6/italian')}
assert len(s)==44685 and all(k==k.strip().lower() for k in s)
x={r['lemma']:r['decision'] for r in table('it45/finish/exceptions')}
assert not s.keys()&x.keys()
db=sqlite3.connect('file:../Interal_D415_dev.sqlite?mode=ro',uri=True)
index=defaultdict(set)
for q in ["select distinct lexeme,word,pos from d414_history where language='it'","select distinct lexeme_id,word,'' from dev_ipm where language='it'","select distinct lexeme,word,'' from d414_candidate join d414_rank using(model,projection) where language='it'"]:
 for i,w,p in db.execute(q):
  index[i,w.split(' (')[0]].add(p)
mapping=dict(noun='NOUN',adj='ADJ',verb='VERB',adv='ADV',prep='ADP',pron='PRON')
def cover():
 for (i,w),pp in sorted(index.items()):
  l=w.lower();t=s.get(l,{}).get('upos','');p=sorted(pp-{''})
  yield i,w,','.join(p),t,('unknown_pos' if not p else 'match' if t in [mapping[a] for a in p] else 'other_pos') if t else x.get(l,'missing')
cov=list(cover());print('index',len(set(i[0] for i in cov)),Counter(r[-1] for r in cov))
write('coverage','id word pos upos status',cov)
diff=Counter()
for l,t,state,why,i,a,w,l1,t1,l2,t2 in rows('finish/retag'):
 diff[l,t,state,l1,t1,l2,t2]+=1
print('retag',sum(diff.values()),sum(v for (*_,a,b,c,d),v in diff.items() if (a,b)!=(c,d)),sum(v for (l,t,st,a,b,c,d),v in diff.items() if (a,b)==(c,d)!=(l,t)))
write('retag','lemma tag state isdt pos1 vit pos2 n',[(*k,v) for k,v in diff.most_common()])
ud=defaultdict(Counter)
for src in ['ISDT','VIT']:
 for line in open('../it45/'+src+'.train'):
  a=line.split('\t')
  if a[0].isdigit():ud[a[1].lower(),a[3]][a[2].lower()]+=1
flags=defaultdict(Counter)
for l,t,w,a,b,c,state,r,k in rows('output/decisions'):
 if state!='ok' or s.get(k,{}).get('upos')!=t:continue
 alt=ud.get((w.lower(),t))
 if t=='NOUN' and k.endswith('o') and w.lower()==k[:-1]+'i' and k[:-1]+'io' in s:flags[k]['check_io:'+k[:-1]+'io']+=a+b+c
 if alt and k not in alt:flags[k]['UD:'+','.join(sorted(alt))]+=a+b+c
for k,r in s.items():
 if r['upos']=='VERB' and not k.endswith(('re','rsi','rre')):flags[k]['verb_form']+=1
 if r['upos']=='NOUN' and k.endswith('i') and any(k[:-1]+v in s for v in 'oa'):flags[k]['possible_plural']+=1
def candidates():
 for l,r in s.items():
  yield l,r['upos'],r['total_count'],json.dumps(flags.get(l,{}),ensure_ascii=False,sort_keys=True)
write('review','lemma upos n signals',[r for r in candidates() if r[3]!='{}' or r[2]=='1'])
print('flagged',len(flags),'rare flagged',sum(s[k]['total_count']=='1' for k in flags))
verbs=[(l,r['total_count']) for l,r in s.items() if 'verb_form' in flags.get(l,{})]
write('noncanonical','lemma count',verbs)
print('verbs',len(verbs),sum(int(n) for l,n in verbs),sum(n=='1' for l,n in verbs))
