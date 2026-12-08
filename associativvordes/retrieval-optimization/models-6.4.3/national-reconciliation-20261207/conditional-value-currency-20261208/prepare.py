"""Generate exact reviewed input for nominal value and monetary currency branches."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={
 'hypervalue':('value',17565,'12343','hyper-',['The amount attached to unusually strong importance; an intensification of the importance assigned to something.','An extreme amount of worth, the value noun in its exact base worth sense.']),
 'valueness':('value',17565,'12343','-ness',['The quality of being a value or value type (a quantified mathematical or abstract value), independently a noun slot under the same earlier substantivized value.','The state of having worth attaches to the exact approved worth sense of the value noun.']),
 'noncurrency':('currency',3317,'3261','non-',['The non- adjective directly negates pertinence to the monetary noun; it is not the homographic general-currentness sense.']),
 'petrocurrency':('currency',3317,'3261','petro-',['','The money paid to oil-producing states uses the exact transactions sense of currency.']),
 'unvaluable':('valuable',19711,'12344','un-',['','Beyond price is an independently distinguished non-estimability reading, not the previously reviewed sense that something is worthless. The inherited value branch is still present.'])}
OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if h['word'] not in D or h['word']=='hypervalue' and h['pos']!='noun':continue
 word,line,mid,pre,notes=D[h['word']]
 [p]=[p for p in S['parents'][word] if p['line']==line or line is None and p['pos']=='adj' and (p['etymology'] or '').startswith('From value + -able')]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['family']==x['family'] and m['word']==word
 sp=([1,0] if h['word']=='hypervalue' else [6,0])[h['slot']] if word=='value' else 0
 quote=p['etymology'].splitlines()[-1];ps=p['senses'][sp]
 assert not(ps['form_of'] or ps['alt_of'])
 parent={z:p[z]for z in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=ps['glosses'],source_pos_slot=sp,sense_id=ps['id'])
 parent.update(membership_pos=p['pos'],membership='et11:membership:'+mid,membership_head=m['word'],membership_sha256=H(m),first_component=m['documented_first_component'],historical_quote=quote,bridge={'worth_gloss':p['senses'][0]['glosses']})
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':notes[h['slot']],'child':child,'parent':parent}
assert len(OUT)==7
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
