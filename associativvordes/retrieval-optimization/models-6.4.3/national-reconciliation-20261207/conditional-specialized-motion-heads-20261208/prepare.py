"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('cytomotive', 'adj', 0): ('motive', 35357, 0, 0, '737', 'cyto-', 'neuter of motivus', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10058229/', 'The research title attests the domain adjective as a name for something causing motion in cells. This is evidence of word usage only. The earlier motion adjective and documented neuter noun share the historical motivus formative.'), ('electromotive', 'adj', 0): ('motive', 35357, 0, 0, '737', 'electro-', 'neuter of motivus', 'https://www.collinsdictionary.com/us/dictionary/english/electromotive', 'The dictionary explicitly gives electro- plus motive and the sense of producing electric current. It selects the motion adjective, not the motive meaning a reason, and the same earlier inherited formative.')}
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
assert len(OUT)==2
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
