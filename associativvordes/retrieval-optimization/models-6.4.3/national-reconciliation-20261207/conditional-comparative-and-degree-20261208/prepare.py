"""Generate exact reviewed scale/domain bridges from named full-head entries."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('outvalue', 'verb', 0): ('value', 17565, 0, 0, '12343', 'out-', 'from Old French value', 'https://historicdictionary.com/word/outvalue', 'Historical headword descriptions independently document exceeding in value, selecting worth rather than appraising an asset. The documented base is the same older value noun, independent of how the later comparative verb was constructed.'), ('ultrarevolutionary', 'adj', 0): ('revolutionary', 51110, 0, 0, '12818', 'ultra-', 'equivalent to revolution + -ary.', 'https://www.dictionary.com/browse/revolutionary', 'The headword is independently recorded as an adjective. Its prefix gives an extreme degree to the whole political revolutionary adjective; the older revolution noun remains the same.'), ('ultrarevolutionary', 'noun', 0): ('revolutionary', 51111, 0, 0, '12818', 'ultra-', 'equivalent to revolution + -ary.', 'https://www.amacad.org/sites/default/files/daedalus/downloads/Wi2007_On-Nonviolence-and-Violence.pdf#page=69', 'The source uses the exact noun for a person and the frozen noun revolutionary names the earlier political role. This is separate from the adjective and preserves the same earlier revolt noun path.')}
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
 if word=='revolutionary':
  [a_adj]=[p0 for p0 in S['parents']['revolutionary'] if p0['line']==51110]
  assert a_adj['etymology']==p['etymology'] and a_adj['senses'][0]['glosses']==[m['gloss']]
  parent['bridge']={r:a_adj[r] for r in ('word','line','edition','raw_sha256','pos')}|dict(attested_gloss=a_adj['senses'][0]['glosses'],source_pos_slot=0,sense_id=a_adj['senses'][0]['id'],historical_quote=quote)
  RANK[x['family']+'|'+x['reference']]=dict(target=model,live=['stage643:model:volu:en:prefix:back:re'],archived=[])
assert len(OUT)==3
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
