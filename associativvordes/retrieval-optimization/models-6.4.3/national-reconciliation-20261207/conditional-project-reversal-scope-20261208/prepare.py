"""Generate exact reviewed scale/domain bridges from named full-head entries."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('deproject', 'verb', 0): ('project', 4200, 0, 0, '5583', 'de-', 'From Latin prōiectus', 'https://books.google.com/books/about/A_Case_Approach_To_Open_Structure_Rhinop.html?id=LmRsAAAAMAAJ', 'The pinned book usage means to reduce an outward projection. Frozen project has the exact physical protrusion verb slot and the same documented Latin participle as the separate noun anchor. The independent geometrical verb also attests reversal. This is purely a lexical observation, not a medical procedure or recommendation.')}
OUT={};RANK={}
for x in map(json.loads,gzip.open(a.queue,'rt')):
 k=x['census_key']+':'+str(x['source'][2]);h=S['children'][k]
 if (h['word'],h['pos'],h['slot']) not in D:continue
 word,line,sp,bs,mid,pre,quote,url,note=D[h['word'],h['pos'],h['slot']]
 [p]=[p for p in S['parents'][word] if p['line']==line]
 raw=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:'+mid,)).fetchone()
 m,model=json.loads(raw[0]),raw[1]
 assert m['family']==x['family'] and m['word']==word and quote.casefold() in p['etymology'].casefold()
 def receipt(s):
  dd=p['senses'][s]
  assert not(dd['form_of'] or dd['alt_of'])
  return {r:p[r]for r in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=dd['glosses'],source_pos_slot=s,sense_id=dd['id'],historical_quote=quote)
 parent=receipt(sp)
 parent.update(membership_pos=p['pos'],membership='et11:membership:'+mid,membership_sha256=H(m),first_component=m['documented_first_component'],bridge=receipt(bs))
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':note}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':note,'child':child,'parent':parent}
 [n]=[n for n in S['parents']['project'] if n['line']==4199]
 assert n['pos']=='noun' and n['etymology']==p['etymology'] and n['senses'][0]['glosses']==[m['gloss']]
 u=json.loads(Path('/tmp/next643/residual-map/final-45-original-usage.json').read_text())[k]
 assert u['source']==x['source'] and u['glosses']==h['glosses']
 [w]=[v for v in u['examples'] if 'Calvin M. Johnson' in (v.get('ref') or '')]
 parent['bridge']={r:n[r] for r in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=n['senses'][0]['glosses'],source_pos_slot=0,sense_id=n['senses'][0]['id'],historical_quote=quote)
 parent['bridge']['exact_usage']=dict(archive_digest=x['source'][3],source_slot=x['source'][2],reference=w['ref'],quotation_sha256=__import__('hashlib').sha256(w['text'].encode()).hexdigest(),additional_lexical_usage='https://docs.rs/xisf/latest/xisf/astrometry/fn.deproject.html')
 RANK[x['family']+'|'+x['reference']]=dict(target=model,live=[],archived=['stage643:model:jac:en:prefix:forward:pro'])
assert len(OUT)==1
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
