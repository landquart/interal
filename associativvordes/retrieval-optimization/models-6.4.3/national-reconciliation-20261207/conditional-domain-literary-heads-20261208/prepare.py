"""Generate exact reviewed perception and response inputs from pinned original articles."""
import argparse,gzip,json,sqlite3
from pathlib import Path
from apply import H,ro,exact_attachment
P=argparse.ArgumentParser()
for n in ('scan','queue','base','out'):P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args();C=sqlite3.connect(ro(a.base),uri=True);S=json.loads(a.scan.read_text())
D={('uncreative', 'adj', 1): ('creative', 27277, 0, 0, '3079', 'un-', 'Borrowed from Late Latin creātīvus', 'https://dictionary.cambridge.org/dictionary/english/uncreative', 'Both clauses in the frozen adjective slot are negative applications of the whole creative adjective, one to a lack of creativity and the other to an activity not requiring it. The separate noun is not included.'), ('transmotivation', 'noun', 0): ('motivation', 97848, 3, 1, '746', 'trans-', 'From motive (verb) + -ation', 'https://www.fulcrum.org/concern/monographs/2b88qc72t', "The coiner explicitly names the literary process in chapter 67 of Palimpsests. It is the attributed reason for a character's action that changes, not a newly created bare motion root."), ('monovacancy', 'noun', 0): ('vacancy', 44071, 5, 0, '12297', 'mono-', 'From Late Latin vacantia', 'https://www.btb.termiumplus.gc.ca/tpv2alpha/alpha-eng.html?i=&index=enr&lang=eng&srchtxt=VACANCY+DEFECT', 'The government terminological record identifies a single unclustered vacant lattice site. The frozen parent contains this technical use, distinct from a position being vacant.'), ('monovacancy', 'noun', 1): ('vacancy', 44071, 5, 0, '12297', 'mono-', 'From Late Latin vacantia', 'https://www.btb.termiumplus.gc.ca/tpv2alpha/alpha-eng.html?i=&index=enr&lang=eng&srchtxt=VACANCY+DEFECT', 'The government terminological record explicitly calls it an individual vacancy defect. The resulting-defect slot and missing-site slot are tracked separately but derive from the same existing vacancy noun.'), ('dispassion', 'noun', 0): ('passion', 18304, 1, 5, '8581', 'dis-', 'from Latin passio', 'https://en.wiktionary.org/wiki/dispassion', 'The exact sense denies powerful emotion, not physical suffering or the historical religious event; the source supplies both readings of the same passion noun and the Latin passio origin.'), ('metacurrency', 'noun', 0): ('currency', 3317, 0, 0, '3261', 'meta-', 'Borrowed from Medieval Latin currentia', 'https://compendium.tallmove.com/mechanics/metacurrency', 'The game terminology explicitly denotes points that players spend outside the fiction. This is a domain extension of the earlier transactional resource noun, not the unrelated idiom being current.')}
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
assert len(OUT)==6
a.out.write_text(json.dumps(OUT,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
