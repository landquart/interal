"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('constantness', 'noun', 0): ('constant', 13794, 0, 1, '11144', '-ness', 'from Latin constantem', 'https://www.floridabuilding.org/fbc/commission/FBC_0813/Code_Admin/DS_2013-031_Supplemental_Information.pdf#page=1', 'The dictionary independently records the quality or state of being constant. The earlier whole adjective constant shares its documented constans ancestor with the substantiated mathematical noun; the younger -ness is after the whole adjective and does not attach directly to st-. The mathematical noun meaning is not substituted for the adjective.'), ('nonmotive', 'adj', 0): ('motive', 35357, 0, 0, '737', 'non-', 'neuter of motivus', 'https://www.govinfo.gov/content/pkg/CFR-2024-title40-vol27/xhtml/CFR-2024-title40-vol27-chapI-subchapG.html', 'The public text has the exact hyphenated adjective for auxiliary equipment not supplying the motive function. The frozen adjective and the independent older anchor share the already documented motion formative, not the current reason meaning of noun motive.')}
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
 nl={'constant':13795,'motive':35355}[word]
 [n]=[n for n in S['parents'][word] if n['line']==nl]
 assert n['pos']=='noun' and n['etymology']==p['etymology']
 if word=='motive':assert m['gloss'] in n['senses'][0]['glosses']
 parent['bridge']['earlier_noun']=dict(line=nl,head=word,shared_formative=m['documented_first_component'],sha256=n['raw_sha256'],sense=n['senses'][bridge_slot]['id'],gloss=n['senses'][bridge_slot]['glosses'])
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':reason}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':reason,'child':child,'parent':parent}
assert len(OUT)==2
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
