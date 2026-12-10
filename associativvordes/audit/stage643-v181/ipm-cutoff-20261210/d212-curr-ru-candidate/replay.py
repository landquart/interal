"""Verify the frozen named/anonymous CURR Russian competitor and produce a conditional distinction."""
import hashlib,json,sqlite3,sys
from pathlib import Path
H='2c33e92bc4cc6307ade3497306c24b095c17add334c9cbb923ebeae2d673714c'
M='stage643:model:curr:ru:prefix:together:con'
p=Path(sys.argv[2]).read_bytes()
assert hashlib.sha256(p).hexdigest()==H
a=json.loads(p)
for archive in a:
 assert {(r['word'],r['pos']) for r in archive['exact_heads']}=={('конкурс','noun'),('конкуренция','noun')}
 for r in archive['exact_heads']:
  etym=' '.join(r.get('etymology_texts',[]) + [r.get('etymology_text','')])
  assert ('concursus' if r['word']=='конкурс' else 'concurrentia') in etym
  assert ('concurrentia' if r['word']=='конкурс' else 'concursus') not in etym
with sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
 def rows(query,*args):
  return db.execute(query,args).fetchall()
 model,=rows('select payload from model where id=?',M)
 m=json.loads(model[0]);f=m['prior_frontier']
 assert f['outside_compared']==1 and f['archive_open']==f['newer_open']==[] and f['global_inventory_certified'] is False
 assert f['outside_open']==[{'word':'конкурс','upper_F':75.9921509211342}]
 assert len(m['candidates'])==1 and m['candidates'][0]['lexeme']=='et11:lexeme:3319'
 rec=[]
 for t in ('stage643_model_rank','stage643_working_rank'):
  p,=rows('select payload from stage643_current_recorded_pool where rank_table=? and model=?',t,M)
  q=json.loads(p[0]); assert q['recorded_competitors']==[['external','конкурс',75.9921509211342,75.9921509211342],['prior:outside_open',None,75.9921509211342,100.0]]
  assert q['strict_recorded_representative'] is None
  rec.append({'rank_table':t,'payload_sha256':hashlib.sha256(p[0].encode()).hexdigest(),'recorded_competitors':q['recorded_competitors']})
 assert not rows("select 1 from membership where json_extract(payload,'$.language')='ru' and json_extract(payload,'$.word')='конкурс'")
out={'model':M,'archive_sha256':H,'recorded_projections':rec,'prior_alias':f['outside_open'][0],
     'candidates':
     {'конкуренция':{'model_status':'admitted in existing broad :con model','ancestor':'concurrentia',
                    'source':'https://www.duden.de/rechtschreibung/Konkurrenz'},
      'конкурс':{'model_status':'not admitted; distinct nominal donor demonstrated, model partition unapproved',
                 'ancestor':'concursus','sources':['https://lexicography.online/etymology/vasmer/конкурс','https://wsjp.pl/haslo/podglad/4229/konkurs/1785356/ortograficzny']}},
     'conclusion':'One exact historical candidate, not two. Different Latin nominal donors refute merger by shared prefix alone; broad existing model has not yet been partitioned, so no winner release or member mutation.',
     'member_or_frequency_writes':0,'global_certified':False}
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
