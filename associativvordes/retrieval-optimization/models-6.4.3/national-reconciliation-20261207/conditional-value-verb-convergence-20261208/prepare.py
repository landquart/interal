"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('misvalue', 'verb', 0): ('value', 17566, 0, 0, '12343', 'mis-', 'from Old French value', 'https://www.merriam-webster.com/dictionary/value', 'Incorrect appraisal selects the explicit English valuation sense. Whether the English verb was built directly on the noun or borrowed from Anglo-French valuer as Merriam-Webster describes, both documented routes retain the old value nominalization.'), ('hypervalue', 'verb', 0): ('value', 17566, 1, 0, '12343', 'hyper-', 'from Old French value', 'https://www.merriam-webster.com/dictionary/value', 'Very high esteem selects the exact English regard sense of value. The documented competing donor histories preserve the same earlier noun-based formative.'), ('hypervalue', 'verb', 1): ('value', 17566, 0, 0, '12343', 'hyper-', 'from Old French value', 'https://www.merriam-webster.com/dictionary/value', 'Overvaluation selects the separate English appraisal sense. Recorded as a distinct source slot, not a second frequency or membership.')}
OUT={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if (h['word'],h['pos'],h['slot']) not in D:continue
 word,line,sp,bridge_slot,mid,pre,quote,url,reason=D[h['word'],h['pos'],h['slot']]
 [p]=[p for p in S['parents'][word] if p['line']==line]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['family']==x['family'] and m['word']==word and quote in p['etymology']
 ps=p['senses'][sp];p0=p['senses'][bridge_slot];assert not(ps['form_of'] or ps['alt_of'] or p0['form_of'] or p0['alt_of'])
 parent={z:p[z]for z in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=ps['glosses'],source_pos_slot=sp,sense_id=ps['id'])
 parent.update(membership_pos=p['pos'],membership='et11:membership:'+mid,membership_head=m['word'],membership_sha256=H(m),first_component=m['documented_first_component'],historical_quote=quote,bridge={'archival_head':p0['glosses'],'archival_head_slot':bridge_slot,'archival_sense':p0['id']})
 [n]=[n for n in S['parents']['value'] if n['line']==17565]
 assert n['pos']=='noun' and n['senses'][0]['glosses']==[m['gloss']] and n['etymology']==p['etymology']
 parent['bridge'].update(archival_head=n['senses'][0]['glosses'],archival_sense=n['senses'][0]['id'])
 parent['bridge']['donor_evidence']=dict(noun_line=17565,noun_sha=n['raw_sha256'],first_component=m['documented_first_component'],sources=['https://www.merriam-webster.com/dictionary/value','https://www.etymonline.com/word/value'],paths=[['Old French value noun','Middle English value noun','Middle English valuen'],['Old French value noun','Anglo-French valuer','Middle English valuen']])
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':reason}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':reason,'child':child,'parent':parent}
assert len(OUT)==3
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
