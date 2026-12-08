"""Generate exact reviewed scale/domain bridges from named full-head entries."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out','rank-expected'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('micromanipulation', 'noun', 1): ('manipulation', 62255, 0, 0, '35', 'micro-', 'from Latin manipulus', 'https://www.dukeupress.edu/seven-faces', 'Charles A. Perrone, Seven Faces, p. 109 is a pinned lexical usage about minute changes in written material. This is the ordinary process of manipulation at a very small scale in a figurative domain; it is not the microscopic objects or social ploy slot.'), ('micromanipulation', 'noun', 2): ('manipulation', 62255, 2, 0, '35', 'micro-', 'from Latin manipulus', 'https://archive.org/details/genderrolespower00lipm', 'Jean Lipman-Blumen, Gender Roles and Power, p. 91 is a pinned attestation of the distinct small-scale interpersonal influence meaning. The earlier parent article independently attests the psychological-influence noun sense.'), ('antiemotional', 'adj', 0): ('emotional', 54873, 0, 0, '744', 'anti-', 'From emotion + -al.', 'https://www.nytimes.com/2009/04/26/magazine/26zen-t.html', 'Chip Brown, Enlightenment Therapy, April 26, 2009, is a pinned example of the exact negative attitude: antiemotional bias opposed to emotions. The earlier whole adjective emotional supplies the shared emotion branch.'), ('nanoaggression', 'noun', 0): ('aggression', 10543, 2, 2, '4947', 'nano-', 'from Latin aggressio', 'https://en.wiktionary.org/wiki/nanoaggression', 'Pinned publications use the word for minor social slights as a degree analogy to microaggression. The frozen literal compound and the analogy retain the whole aggression noun for hostile acts rather than adding a formative to the bare root.')}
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
 named={('micromanipulation',1):'Charles A. Perrone',('micromanipulation',2):'Jean Lipman-Blumen',('antiemotional',0):'Chip Brown',('nanoaggression',0):'Thomas Tsakalakis'}
 use=json.loads(Path('/tmp/next643/residual-map/pinned-original-usage.json').read_text())[h['word']][h['slot']]
 assert use['id']==h['source_sense_id'] and use['g']==h['glosses']
 [proof]=[v for v in use['examples'] if named[h['word'],h['slot']] in (v.get('ref') or '')]
 parent['bridge']['usage']=dict(archive_source_digest=x['source'][3],slot=x['source'][2],reference=proof['ref'],quotation_sha256=__import__('hashlib').sha256(proof['text'].encode()).hexdigest())
 expected={'emotional':'stage643:model:mov:en:prefix:out:ex','aggression':'stage643:model:grad:en:prefix:direction:ad'}
 if word in expected: RANK[x['family']+'|'+x['reference']]=dict(target=model,live=[],archived=[expected[word]])
assert len(OUT)==4
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
a.rank_expected.write_text(json.dumps(RANK,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
