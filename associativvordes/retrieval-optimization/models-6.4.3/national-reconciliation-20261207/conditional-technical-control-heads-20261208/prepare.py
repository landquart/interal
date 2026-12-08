"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('distributary', 'noun', 0): ('distribute', 49114, 0, 0, '12235', '-ary', 'From Latin distributus', 'https://pubs.usgs.gov/sir/2011/5067/pdf/sir2011-5067.pdf#page=17', 'The historical adjective distributes and the separate modern technical noun names an outflow which divides the flow. Frozen distribute is the whole apportioned-delivery verb from Latin distributus; no earlier independently lexicalized abstract distribution noun is required. The existing adjective comparison is not modified.'), ('bioregulator', 'noun', 0): ('regulator', 124285, 4, 0, '189', 'bio-', 'From regulate + -or.', 'https://vitrinelinguistique.oqlf.gouv.qc.ca/fiche-gdt/fiche/26543618/regulateur-biologique', 'The controlled vocabulary defines the appropriate biological-control noun. This is documentary linguistic evidence only; a process or substance is not identified beyond the scope of the exact archived term.'), ('bronchoprovocation', 'noun', 0): ('provocation', 52194, 1, 0, '12674', 'broncho-', 'from Late Latin prōvocātiō', 'https://meshb.nlm.nih.gov/record/ui?ui=D001985', 'The controlled terminology attests the specialized name as provocation of the airway; the earlier noun denotes a provoking act. The review concerns only the lexical head and does not include procedures or medical recommendations.')}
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
assert len(OUT)==3
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
