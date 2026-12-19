from score import *
def rows(p):
 return list(csv.DictReader(open(p+'.tsv'),delimiter='\t'))
metrics={(r['model'],r['data'],r['group']):r for r in rows('scores')}
assert len(open('alignment.log').readlines())==20
for m in models:
 t=metrics[m,'all','all']
 assert int(t['n'])==78937 and int(metrics[m,'web','all']['n'])==65
 for col in ['n','matched','lemmas','upos','joint']:
  assert int(t[col])==sum(int(metrics[m,k,'all'][col]) for k in dbs[2:])
  assert int(metrics[m,'all','lex'][col])==sum(int(metrics[m,'all',k][col]) for k in ('NOUN','ADJ','VERB','ADV'))
 assert sum(x['model']==m for x in rows('errors'))==int(t['n'])-int(t['joint'])
 assert sum(int(x['n']) for x in rows('slices') if x['model']==m and x['slice'] in ('single','contraction','other_mwt'))==int(t['n'])
 print(m,t['lemma_pct'],t['upos_pct'],t['joint_pct'])
assert len(rows('paired'))==3
print('OK')
