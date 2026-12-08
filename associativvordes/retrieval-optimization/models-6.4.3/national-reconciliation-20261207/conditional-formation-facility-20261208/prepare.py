"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('preformation', 'noun', 0): ('formation', 27853, 2, 1, '4401', 'pre-', 'from Latin fōrmātiō', 'https://en.wiktionary.org/wiki/preformation', 'The ordinary reading explicitly means formation taking place beforehand; the whole established process noun is the immediate parent.'), ('preformation', 'noun', 1): ('formation', 27853, 2, 1, '4401', 'pre-', 'from Latin fōrmātiō', 'https://www.ncbi.nlm.nih.gov/books/NBK9974/', 'The established historical theory uses preformation for organs already formed in miniature. This is a separate lexical slot based on the sense of formation as assuming characteristics, not on the rock-layer or military meanings.'), ('bioremoval', 'noun', 0): ('removal', 48029, 0, 1, '752', 'bio-', 'From remove + -al.', 'https://pubmed.ncbi.nlm.nih.gov/24122163/', 'The primary published usage describes pollutant removal as a process. It is the broader literal removal noun, not the bank-office dismissal sense. Both documented senses share the same frozen article and earlier remove branch.'), ('infacility', 'noun', 0): ('facility', 53204, 3, 0, '1112', 'in-', 'Latin facilitās', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC9169973/', 'Primary usage attests infacility as a sluggish visual adjustment from near to far, i.e. absence of facility as dexterity. Not a negation of the building or infrastructure sense.')}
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
assert len(OUT)==4
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
