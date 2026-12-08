"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('bioaccessible', 'adj', 0): ('accessible', 895, 4, 0, '2461', 'bio-', 'from Late Latin accessibilis', 'https://doi.org/10.1111/j.1750-3841.2007.00274.x', 'The published usage is the physical availability reading: a nutrient is accessible to the relevant organism. Source evidence is lexical only, not a practical protocol.'), ('antidictionary', 'noun', 0): ('dictionary', 1, 0, 0, '3650', 'anti-', 'from Medieval Latin dictiōnārium', 'https://globals.ieice.org/en_transactions/fundamentals/10.1093/ietfec/e90-a.11.2533/_p', 'The primary article defines the technical noun as a list of minimal missing words for a string, the complement-like analogue to a dictionary as a lexical list. It does not derive from the independent programming sense of an associative array.'), ('recognizability', 'noun', 0): ('recognizable', 92504, 0, 0, '2863', '-ability', 'From recognize + -able.', 'https://en.wiktionary.org/wiki/recognizability', 'The state or quality is ability to be recognized, not the result of being recognizable. Frozen source writes recognize plus -ability; the linked adjective recognizable supplies the independently attested ability bridge and both reproduce the earlier re- model.')}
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
 if h['word']=='recognizability':
  [v]=[q for q in S['parents']['recognize'] if q['line']==38507]
  vraw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:2858',)).fetchone()
  vv=json.loads(vraw[0]);assert vv['word']=='recognize' and vv['documented_first_component']==m['documented_first_component'] and vraw[1]==model and 'from Latin recognoscere' in v['etymology']
  parent['bridge']['earlier_verb']=dict(line=38507,head='recognize',sha256=v['raw_sha256'],sense=v['senses'][0]['id'],model=model,first_component=vv['documented_first_component'],membership_sha256=H(vv),adj_equation='From recognize + -able.')
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':reason}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':reason,'child':child,'parent':parent}
assert len(OUT)==3
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
