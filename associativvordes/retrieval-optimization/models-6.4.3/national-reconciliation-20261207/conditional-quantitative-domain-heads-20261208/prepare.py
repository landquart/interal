"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('micromanipulation', 'noun', 0): ('manipulation', 62255, 0, 0, '35', 'micro-', 'from Latin manipulus', 'https://en.wiktionary.org/wiki/micromanipulation', 'The literal source reading restricts handling of physical objects to microscopic scale. Separate figurative or social source slots are not cleared.'), ('unimodal', 'adj', 0): ('modal', 90589, 0, 0, '7617', 'uni-', 'from Medieval Latin modālis', 'https://en.wiktionary.org/wiki/unimodal', 'The general one-mode reading directly restricts the mode count of the whole already attested modal adjective.'), ('unimodal', 'adj', 1): ('modal', 90589, 5, 0, '7617', 'uni-', 'from Medieval Latin modālis', 'https://en.wiktionary.org/wiki/unimodal', 'The exact source adds one local maximum. The frozen parent adjective specifically attests the statistical sense of mode.'), ('semiregular', 'adj', 0): ('regular', 3645, 4, 4, '184', 'semi-', 'from rēgula', 'https://en.wiktionary.org/wiki/semiregular', 'The ordinary reading attenuates the regular pattern adjective, not a specialized mathematical term.'), ('semiregular', 'adj', 2): ('regular', 3645, 2, 4, '184', 'semi-', 'from rēgula', 'https://graphsearch.epfl.ch/en/concept/1548894', 'The exact geometry slot invokes regular polygon faces of multiple types arranged alike at every vertex; the frozen parent has the exact mathematical regular-polygon sense. This does not resolve the distinct topology slot.')}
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
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':reason}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':reason,'child':child,'parent':parent}
assert len(OUT)==5
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
