import sqlite3
from position import query
def check(prons,expected,rates=(2,4),other=None):
 d=sqlite3.connect(':memory:')
 d.executescript('create table pronunciation_observation(lang,word,line,idx,ipa);create table indexed_lemma_rate(lang,word,ipm);')
 inp=[]
 for n,ipa in enumerate(prons):
  d.execute('insert into pronunciation_observation values(?,?,?,?,?)',('en','test',n,0,ipa))
  inp.append([n,0,0,1,ipa[0]])
 for rate in rates:d.execute('insert into indexed_lemma_rate values(?,?,?)',('en','test',rate))
 rows=[{'lang':'en','word':'test','reviewed_segments':inp}]
 if other:
  d.execute('insert into pronunciation_observation values(?,?,?,?,?)',('en','other',99,0,'ba'))
  d.execute('insert into indexed_lemma_rate values(?,?,?)',('en','other',other))
  rows.append({'lang':'en','word':'other','reviewed_segments':[[99,0,0,1,'b']]})
 result=query(d,['p','b'],rows,{'en':'Germanic'})
 shares=result['shares'].get('en',{})
 assert all(abs(shares.get(k,0)-v)<1e-12 for k,v in expected.items()),(result,expected)
 assert abs(sum(shares.values())-1)<1e-12
check(['pa','ba'],{'p':.5,'b':.5})
check(['pa','pa','ba'],{'p':.5,'b':.5})
check(['pa','pɑ','ba'],{'p':2/3,'b':1/3})
check(['pa','ba'],{'p':.25,'b':.75},other=3)
check(['pa','a'],{'p':.75,'b':.25})
check(['pa'],{'p':1,'b':0})
print('6 pronunciation-weight regression tests passed')
