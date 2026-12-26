from r24prep import *
import csv,unicodedata
a=sqlite3.connect('file:/tmp/d424-r24-verified.sqlite?mode=ro',uri=True);rr={k:v for k,v in R.items() if a.execute('select status from derivative_scope_ledger_r24 where source_row_id=?',(f'GLeMM2:{k[0]}:{v[0]}',)).fetchone()[0]=='needs_evidence'}
f=A/'auxiliary/r20refs';read=lambda n:csv.DictReader((f/n).open(encoding='utf-8-sig'));L={'French':'fr','Spanish':'es','English':'en','Italian':'it','Russian':'ru','German':'de'};ls={t['ID']:L[t['Name']] for t in read('IDS-languages.csv') if t['Name'] in L};pars={t['ID']:t for t in read('IDS-parameters.csv')};wanted={(l,v[j]) for (l,i),v in rr.items() for j in [1,2]};hits=collections.defaultdict(list)
for r in read('IDS-forms.csv'):
 l=ls.get(r['Language_ID']);w=unicodedata.normalize('NFC',r['Form'])
 if (l,w) in wanted:
  t=pars[r['Parameter_ID']];hits[l,w].append((r['ID'],t.get('Concepticon_Gloss') or t['Name']))
out={f'GLeMM2:{l}:{v[0]}':[hits[l,v[1]],hits[l,v[2]]] for (l,i),v in rr.items()};print('child,parent,both',sum(bool(x) for x,y in out.values()),sum(bool(y) for x,y in out.values()),sum(bool(x and y) for x,y in out.values()));json.dump(out,open('/tmp/r25-ids-private.json','w'))
for (l,i),v in rr.items():
 if l!='en' and hits[l,v[2]] and i in (89,81,56,106,46,65,91,105,1):print(l,i,v[1],v[2],hits[l,v[2]])
