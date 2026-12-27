"""Private source → public sense receipts only. Keep the two PWN verbs separate; uncertain introductions/events are not votes."""
import sys,json,pathlib
from r81_scope_receipts import rec
rows={}
for t,l,f,w,ix in [
 ('00772967-v','en','r78-bnc-expanded.PRIVATE.json','present/VERB',[18,25,47,54]),
 ('00772967-v','es','r48-es-complete.PRIVATE.json','presentar',[21,35,39,45,54,55,71]),
 ('00772967-v','it','r66-it-full.PRIVATE.json','presentare',[18,42,51,72]),
 ('00901103-v','it','r66-it-full.PRIVATE.json','presentare',[32])]:
 d=rec(f,w,ix,t+' '+('bringing an argument, evidence or explanation to the attention of the mind' if t=='00772967-v' else 'bringing two people into personal acquaintance; one unambiguous in-person invitation and introductions, not a public launch.'));assert d['lower']>=.5
 rows[t+':'+l]=d
pathlib.Path('r96-present-national-measurements.json').write_text(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n');print({k:round(v['lower'],3) for k,v in rows.items()})
