"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('nonsubscriber', 'noun', 0): ('subscriber', 99405, 0, 2, '489', 'non-', 'From subscribe + -er.', 'https://dictionary.cambridge.org/dictionary/english/subscriber', "Laurie Goodstein's 2009 usage specifically describes someone who does not subscribe to a service. Cambridge independently gives the purchasing or membership subscriber noun. The whole agentive noun remains under the established earlier branch."), ('oversubscriber', 'noun', 0): ('subscriber', 99405, 2, 2, '489', 'over-', 'From subscribe + -er.', 'https://dictionary.cambridge.org/dictionary/english/subscriber', 'Capital Markets by Fabozzi and Modigliani, p. 136 records oversubscribers in a stock issuance. Cambridge documents the financial subscriber noun as signing and promising to buy shares. This lexical proof concerns the whole agentive noun, not investment advice or the computer-system reading.')}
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
 usage=json.loads(Path('/tmp/next643/residual-map/final-45-original-usage.json').read_text())[k]
 named={'nonsubscriber':'Laurie Goodstein','oversubscriber':'Frank J. Fabozzi'}
 assert usage['source']==x['source'] and usage['glosses']==h['glosses']
 [u]=[v for v in usage['examples'] if named[h['word']] in (v.get('ref') or '')]
 parent['bridge']['usage']=dict(archive_source_digest=x['source'][3],slot=x['source'][2],reference=u['ref'],quotation_sha256=__import__('hashlib').sha256(u['text'].encode()).hexdigest())
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':reason}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':reason,'child':child,'parent':parent}
assert len(OUT)==2
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
