import copy,json,sys
from pathlib import Path
from compile import ro,verify
x=json.loads(Path(__file__).with_name('locks.json').read_text())
b=x['models'];s=x['source_witnesses']
with ro(sys.argv[1]) as c:
 assert len(verify(c,b,s)['models'])==4
 for target,change in (
  ('stage643:model:flex:de:prefix:back:re:postroot:agent:or',lambda z:z['routes'].pop('beissreflex\tnoun')),
  ('stage643:model:reg:de:prefix:intensive:con:postroot:quality:iv',lambda z:z['routes']['korrigieren']['source_lexical_rows'].pop()),
 ):
  y=copy.deepcopy(b);change(y[target])
  try:verify(c,y,s)
  except (ValueError,KeyError):pass
  else:raise AssertionError(target)
 for word,change in (
  ('Beißreflex',lambda z:z['senses'].pop()),
  ('korrigieren',lambda z:z.update(etymology_text='from korrektiv',etymology_texts=[])),
 ):
  y=copy.deepcopy(s)
  for edition in y:
   for row in edition['heads']:
    if row['word']==word:change(row)
  try:verify(c,b,y)
  except (ValueError,KeyError):pass
  else:raise AssertionError(word)
print('4 negative guards passed')
