"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('pedomotive', 'adj', 0): ('motive', 35357, 1, 0, '737', 'pedo-', 'neuter of motivus', 'https://classic.net.bible.org/lexicon.php/lexicon.php?word=pedomotive', 'Webster confirms foot-powered motion. The existing noun-anchor descends from the neuter of the directly documented motion adjective, so the first formative is shared across the historical branches, not inferred from spelling.'), ('magnetomotive', 'adj', 0): ('motive', 35357, 0, 0, '737', 'magneto-', 'neuter of motivus', 'https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1011-92_VOL1.pdf#page=61', 'The usage explicitly gives flux-producing magnetomotive force. The archived noun derives from the neuter of the documented motion adjective, preserving the earlier first formative.'), ('remotivation', 'noun', 0): ('motivation', 97848, 1, 1, '746', 're-', 'From motive (verb) + -ation', 'https://www.psychiatry.org/getattachment/bed1771c-7b4d-4898-923a-449864bca16b/ips_syllabus_1990.pdf#page=101', 'The historical professional association attests remotivation as the name of the practice; the frozen definition specifies re-establishing interest. This is a lexical observation, not a medical efficacy assessment.'), ('reimpose', 'verb', 0): ('impose', 8566, 3, 0, '9139', 're-', 'Latin impōnere', 'https://en.wiktionary.org/wiki/reimpose', 'The frozen definition explicitly denotes doing again what the full earlier verb denotes. This only records the historical first formative; it does not identify a narrower sense-specific frequency.')}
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
 if word=='motive':
  [noun]=[q for q in S['parents'][word] if q['line']==35355]
  assert noun['senses'][0]['glosses']==[m['gloss']] and noun['etymology']==p['etymology'] and 'neuter of motivus' in noun['etymology']
  parent['bridge']['earliest_adjective_link']=dict(noun_article_line=35355,noun_pos_slot=0,noun_sense_id=noun['senses'][0]['id'],noun_sha256=noun['raw_sha256'],cross_pos_relation='noun derived from the neuter of the adjective')
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':reason}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':reason,'child':child,'parent':parent}
assert len(OUT)==4
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
