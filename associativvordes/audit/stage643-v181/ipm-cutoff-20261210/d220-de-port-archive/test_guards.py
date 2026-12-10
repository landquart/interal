import copy,json,sys
from pathlib import Path
from compile import ro,verify
x=json.loads(Path(__file__).with_name('locks.json').read_text())
b=x['models'];s=x['source_witnesses']
with ro(sys.argv[1]) as c:
 assert len(verify(c,b,s)['models'])==6
 for suffix,k,change in (
  ('english-pivot:transporter','transportierer\tnoun',lambda z:z.__setitem__('preserved_historical_role',None)),
  ('german-pivot:importeur','problemimport\tnoun',lambda z:z.__setitem__('preserved_historical_role',None)),
  ('german-pivot:exporteur','exporthafen\tnoun',lambda z:z['preserved_historical_role'].__setitem__(2,'0'*64)),
  ('german-pivot:exporteur','exporthafen\tnoun',lambda z:z.__setitem__('separate_destination','stage643:model:port:de:german-pivot:exporteur')),
 ):
  y=copy.deepcopy(b);change(y['stage643:model:port:de:'+suffix]['routes'][k])
  try:verify(c,y,s)
  except ValueError:pass
  else:raise AssertionError(suffix)
print('4 safeguards passed')
