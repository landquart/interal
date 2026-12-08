"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('microadventure', 'noun', 0): ('adventure', 19214, 2, 1, '990', 'micro-', 'from Old French aventure', 'https://alastairhumphreys.com/my-adventures/microadventures/', 'The author explicitly defines a microadventure as a short local adventure. The undertaking is an event of the inherited noun, not the verb or the technical gaming sense.'), ('unartificial', 'adj', 0): ('artificial', 10420, 0, 0, '1171', 'un-', 'borrowed from Latin artificiālis', 'https://webstersdictionary1828.com/Dictionary/unartificial', 'Webster gives not made by art, specifically negating the whole man-made adjective.'), ('overmodest', 'adj', 0): ('modest', 12085, 0, 0, '7621', 'over-', 'from Latin modestus', 'https://en.wiktionary.org/wiki/overmodest', 'Frozen equation and gloss specify excessive modesty; the parent bridge uses the personal modesty reading, not a numerically modest price.'), ('reexpose', 'verb', 0): ('expose', 12662, 0, 0, '9137', 're-', 'from Latin expōnō', 'https://en.wiktionary.org/wiki/reexpose', 'The exact frozen definition repeats the existing verb expose, rather than forming an independent construction with the family root; no frequencies or sense ranking inferred.')}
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
