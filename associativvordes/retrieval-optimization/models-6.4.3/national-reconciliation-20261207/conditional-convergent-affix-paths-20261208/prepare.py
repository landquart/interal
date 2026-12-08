"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('seropositivity', 'noun', 0): ('positivity', 257424, 0, 0, '9147', 'sero-', 'From positive + -ity.', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC8509702/', 'The published use refers to the state of being seropositive. The two frozen decompositions add the same elements in different orders and retain the documented earlier positivus adjective. This is only a lexical observation.'), ('seropositivity', 'noun', 1): ('positivity', 257424, 1, 0, '9147', 'sero-', 'From positive + -ity.', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10790408/', 'The published prose uses seropositivity as a percentage of a population, attesting the separate prevalence noun reading. Both frozen derivations retain the earlier positivus adjective. This is only a lexical observation.'), ('motiveness', 'noun', 0): ('motive', 35357, 0, 0, '737', '-ness', 'neuter of motivus', 'https://en.wiktionary.org/wiki/motiveness', 'The attested meaning mobility selects the motion adjective, not the motive meaning reason. That adjective and the independently anchored neuter noun provably share the historical motivus formative. The newer -ness does not touch the family element.')}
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
 if h['word']=='seropositivity':
  [pos]=[q for q in S['parents']['positive'] if q['line']==24972]
  [sero]=[q for q in S['parents']['seropositive'] if q['line']==274599]
  pp=C.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:9146',)).fetchone()
  aa=json.loads(pp[0]);assert aa['word']=='positive' and aa['family']==m['family'] and aa['documented_first_component']==m['documented_first_component']=='-ivus' and model==pp[1]
  assert aa['gloss'] in pos['senses'][1]['glosses'] and 'from Latin positivus' in pos['etymology'] and 'From sero- + positive.' in sero['etymology'].splitlines() and 'From positive + -ity.' in p['etymology'].splitlines()
  parent['bridge']['convergence']=dict(paths=[['positive','seropositive','seropositivity'],['positive','positivity','seropositivity']],positive=dict(line=24972,sense=pos['senses'][22]['id'],sha256=pos['raw_sha256'],membership='et11:membership:9146',membership_sha256=H(aa),first_component=aa['documented_first_component']),seropositive=dict(line=274599,sense=sero['senses'][0]['id'],sha256=sero['raw_sha256']),sero_equation='From sero- + positive.',positive_parent_equation='From positive + -ity.')
 else:
  [noun]=[q for q in S['parents']['motive'] if q['line']==35355]
  assert m['gloss'] in noun['senses'][0]['glosses'] and noun['etymology']==p['etymology'] and 'neuter of motivus' in noun['etymology']
  parent['bridge']['motion_neuter']=dict(line=35355,head='motive',sense=noun['senses'][0]['id'],sha256=noun['raw_sha256'],relation='neuter of motivus')
 [eq]=[z for z in h['etymology'].splitlines() if exact_attachment(h['word'],word,pre,z)]
 child={z:h[z]for z in ('edition','line','slot','raw_sha256','source_sense_id','word','pos','glosses')}|{'equation':eq,'citation':{'url':url,'semantic_witness':reason}}
 OUT[k]={'family':x['family'],'reference':x['reference'],'model':model,'prefix':pre,'interpretation':reason,'child':child,'parent':parent}
assert len(OUT)==3
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
