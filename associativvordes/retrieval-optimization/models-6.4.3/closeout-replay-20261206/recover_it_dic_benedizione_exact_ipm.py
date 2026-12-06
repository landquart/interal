from pathlib import Path
import gzip,json,sys
from automatic_frequency import canon,digest,dbread
O=Path(__file__).parent;R=Path(sys.argv[1]);file=Path(sys.argv[2]);d=dbread(R/'index.sqlite')
raw=json.load(open(O/'dic-155-raw-source-review.json'))['benedizione']
i=raw['lexeme'];w='benedizione';p=raw['locked_obs'][0]
assert d.execute("select id from ipm_lexeme where language='it' and word=?",(w,)).fetchall()==[(i,)]
ms=d.execute("select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.lexeme_id=?",(i,)).fetchall()
assert len(ms)==1 and ms[0][1:] and ms[0][1:4]==('et11:sense:3742','et11:family:dic','stage643:model:dic:it:prefix:well:bene')
a=json.loads(ms[0][-1]);assert a['archive_membership_id']=='et11:membership:3742' and a['authority']=='owner_confirmed_exact_model_review'
assert not d.execute('select 1 from residual where id=? and protected=1',(ms[0][0],)).fetchone()
controls=[x for x in json.load(open(O/'dic155_original_lemma_controls.json')) if x['word']==w];assert len(controls)==2 and all(x['finished'] and x['exact_identity_match'] and x['count']==12625 for x in controls)
loci=[{'source_sha256':x['source_pin'],'loci':[{k:t[k] for k in ('line','pos','raw_sha256')} for t in x['observations'][w]]} for x in json.load(open(O/'dic155-native-case-cache.json')) if x['observations'].get(w)]
assert loci and all(t['pos']=='noun' for a in loci for t in a['loci'])
p1={'lexeme':i,'word':w,'language':'it','source':'it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json',
'raw_sha256':'3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd','source_sha256':'aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1',
'IPM':[p,p],'raw_lines':raw['raw'],'morph_loci':[r+['NOUN'] for r in raw['morph']],'scope':'verified_lexeme_not_sense','sense_IPM_certified':False,
'token_POS_certified':True,'tagged_source_controls':controls,'tagged_source_controls_sha256':digest(O/'dic155_original_lemma_controls.json'),
'publisher_lexical_head':{'treccani':{'url':'https://www.treccani.it/vocabolario/benedizione/','pos':'s. f.','head':'benedizióne'},'de_mauro':{'url':'https://dizionario.internazionale.it/parola/benedizione','pos':'s.f.','head':'benedizione'}},
'frozen_recipient_loci':loci,'archived_bindings':[dict(scope=m,sense_locator=t,family=f) for m,t,f,*_ in ms],
'evidence_id':'stage643-itwac-exclusive-lexical:'+i}
file.write_bytes(gzip.compress((canon(p1)+'\n').encode(),mtime=0));print(digest(file),ms[0][:4],loci)
