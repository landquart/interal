from pathlib import Path
import gzip,json,sys
from automatic_frequency import canon,digest,dbread,recalc,intersect
O=Path(__file__).parent;R=Path(sys.argv[1]);file=Path(sys.argv[2]);d=dbread(R/'index.sqlite')
raws={x['word']:x for x in json.load(open(O/'shortlist.json')).values()}
S='it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
src={i:json.loads(p)['lock'] for i,p in d.execute("select id,payload from ipm_source where language='it'")}
assert src[S]['sha256']=='aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1'
o=dbread(Path('interal643-work/Interal_6.4_owner_batch_applied/effective-index.sqlite'))
ct=O/'it157_original_lemma_controls.json';controls=json.load(open(ct));native=json.load(open(O/'native-authority-cache.json'))
meta={
'abitazione':(5280,'https://www.treccani.it/vocabolario/abitazione_res-ec54e427-000b-11de-9d89-0016357eee51/','Single feminine noun head; dwelling house matches archival casa dove si risiede and De Mauro dimora. No different readings treated as separate lemmas.'),
'cognizione':(2891,'https://www.treccani.it/vocabolario/cognizione/','Same single feminine noun from cognitio in both editors, whose knowledge/result-of-knowing reading matches archival risultato del conoscere. Lexical, not a separate count of that reading versus expertise or legal use.'),
'emozione':(802,'https://www.treccani.it/vocabolario/emozione_res-6b5bee4d-001a-11de-9d89-0016357eee51/','Both single feminine noun heads describe the archived triggered mental reaction. French mediation versus direct Late Latin is a disagreement on the same present-day item, not two modern homographs. Accepted model is not altered.'),
'corporazione':(3065,'https://www.treccani.it/vocabolario/corporazione/','Both single feminine noun dictionaries describe the historical association/corporación and modern corporate extensions under one head. Differences in proposed Latin-versus-English mediation do not license a second modern homographic noun or a change to the already fixed model.')
}
packet=[];summ={}
for w,(n,pub,reason) in meta.items():
 q=raws[w];i='et11:lexeme:'+str(n);ar='et11:membership:'+str(n);ss='et11:sense:'+str(n)
 assert len(q['raw'])==1 and q['raw'][0][1]==w and all(z[1]==z[2]==w and z[-1]=='NOUN' for z in q['morph'])
 cr=[x for x in controls if x['word']==w];assert len(cr)==2 and all(x['finished'] and x['exact_identity_match'] and x['count']==q['raw'][0][2] for x in cr)
 assert d.execute("select id from ipm_lexeme where language='it' and word=?",(w,)).fetchall()==[(i,)]
 m=d.execute("select m.id,m.sense_id,m.family,b.model_id,b.F_lower,b.F_upper,b.typed_frequency from binding b join membership m on b.membership_id=m.id where m.lexeme_id=?",(i,)).fetchall()
 assert len(m)==1 and m[0][0:2]==(ar,ss) and m[0][-1]==0
 a=json.loads(o.execute('select payload from archival_diagnostic where id=?',(ar,)).fetchone()[0]);assert (a['word'],a['sense_id'],a['lexeme_id'],a['family_id'])==(w,ss,i,m[0][2])
 assert not o.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where lower(e.word)=? and e.language='it' and d.status='excluded'",(w,)).fetchone()
 assert not d.execute('select 1 from residual where id=? and protected=1',(ar,)).fetchone()
 p=json.loads(d.execute('select payload from ipm_lexeme where id=?',(i,)).fetchone()[0]);assert not p['typed_frequency'] and not p['conflicts']
 point=float(q['IPM']);pIP=[point]*2;L=dict(p['IPM']);assert L[S]==[0,point];L[S]=intersect(L[S],pIP);f,_=recalc(src,L)
 for _,z in p['legacy_F_constraints']:f=intersect(f,z)
 assert f is not None and f[0]>p['F'][0] and f[1]<=p['F'][1]+1e-10
 loci=[{'source_sha256':x['source_pin'],'loci':[{k:t[k] for k in ('line','pos','raw_sha256')} for t in x['observations'][w]]} for x in native]
 assert all(z['loci'] and all(i['pos']=='noun' and i.get('etymology_number') is None for i in z['loci']) for z in loci)
 packet.append(dict(lexeme=i,word=w,language='it',source=S,raw_sha256='3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd',source_sha256=src[S]['sha256'],
 IPM=pIP,raw_lines=q['raw'],morph_loci=q['morph'],scope='verified_lexeme_not_sense',sense_IPM_certified=False,token_POS_certified=True,
 tagged_source_controls=cr,tagged_source_controls_sha256=digest(ct),
 publisher_lexical_head={'treccani':{'url':pub,'pos':'s. f.'},'de_mauro':{'url':'https://dizionario.internazionale.it/parola/'+w,'pos':'s.f.'},'identity_bridge':reason},
 frozen_recipient_loci=loci,archived_bindings=[dict(scope=s,sense_locator=t,family=f) for s,t,f,*_ in m],
 exact_locked_archive_locus=a['locator'],archive_exact_gloss=a['gloss'],evidence_id='stage643-itwac-exclusive-lexical:'+i))
 summ[w]={'IPM':pIP,'old_F':p['F'],'new_F':f,'scope':ar,'model':m[0][3]}
file.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in sorted(packet,key=lambda q:q['lexeme'])).encode(),mtime=0))
r={'sha256':digest(file),'input_replay_sha256':digest(R/'index.sqlite'),'lexemes':len(packet),'projections':summ,'no_canonical_changes':True,'tagged_source_controls_sha256':digest(ct)}
file.with_suffix('.receipt.json').write_text(canon(r)+'\n');print(canon(r))
