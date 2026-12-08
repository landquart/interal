"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('denaturalization', 'noun', 0): ('naturalization', 140214, 0, 0, '7912', 'de-', 'From Middle French naturalisation.', 'https://www.cnrtl.fr/etymologie/d%C3%A9naturaliser', 'The pinned Derrida usage is the change-of-nature reading, not the citizenship reading. TLFi separately attests this sense of dénaturaliser in 1578 and derives it from naturaliser; its independent entries trace naturaliser to naturalis and dénaturalisation to dénaturaliser. The frozen outer-prefix path and the documented French verbal path both preserve the earlier natura branch.'), ('uncreative', 'noun', 0): ('creative', 27277, 0, 0, '3079', 'un-', 'Borrowed from Late Latin creātīvus', 'https://www.solonohio.gov/DocumentCenter/View/3593/The-Uncreatives-by-Annie-Roman-1#page=9', 'The published play uses the independent substantive plural for uncreative people. The frozen adjective and noun entries independently share Late Latin creativus. Either the negated noun or converted adjective retains the earlier formative.')}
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
 if h['word']=='denaturalization':
  u=json.loads(Path('/tmp/next643/residual-map/final-45-original-usage.json').read_text())[k]
  assert u['source']==x['source'] and u['glosses']==h['glosses']
  [w]=[v for v in u['examples'] if 'Derrida' in (v.get('ref') or '')]
  parent['bridge']['additional_paths']=dict(first_component=m['documented_first_component'],french_path=['natura','naturalis','naturaliser','dénaturaliser','dénaturalisation'],historic_change_reading_year=1578,urls=['https://www.cnrtl.fr/etymologie/naturaliser','https://www.cnrtl.fr/etymologie/d%C3%A9naturaliser','https://www.cnrtl.fr/etymologie/d%C3%A9naturalisation'],english_usage=dict(digest=x['source'][3],reference=w['ref'],quotation_sha256=__import__('hashlib').sha256(w['text'].encode()).hexdigest()))
 else:
  [n]=[n for n in S['parents']['creative'] if n['line']==27278]
  assert n['pos']=='noun' and n['etymology']==p['etymology'] and 'Late Latin creātīvus' in n['etymology']
  parent['bridge']['historic_noun_bridge']=dict(line=27278,head='creative',first_pivot='creativus',sha256=n['raw_sha256'],sense=n['senses'][0]['id'])
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':reason}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':reason,'child':child,'parent':parent}
assert len(OUT)==2
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
