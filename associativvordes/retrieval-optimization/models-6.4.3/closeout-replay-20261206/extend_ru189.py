from recover_sharoff_ru_pos_strata import *
from automatic_frequency import dbread,canon
import gzip, json,hashlib
O=Path('/tmp/stage643-freq')
R=Path('interal643-work/replay-189')
c=dbread(R/'index.sqlite')
allrows=json.load(gzip.open(O/'ru189-ledger.json.gz'))
out=[json.loads(l) for l in gzip.open(O/'ru189-exact.jsonl.gz','rt')]
ev={
 'режим':(10338,'f8ff4a0026316a2ed9da178f15afd77d758011b17cd25231a14cafe091e44eb9','порядок управления, установленный порядок','regime (mode of rule or management)',[0,1]),
 'юриспруденция':(37908,'56b5a48ce0e4b044069f8d8e05ddf201be8662dbfa29964ebd47d1c7358cde07','jurisprudence','jurisprudence',[0]),
 'формат':(15813,'e11559934a7580c273a61b9e9ccac4bba51325a26f992915a42b7b150b3c9928','полигр. размер книги или другого печатного издания, листа, карточки и т. п.','size, format',[0]) }
nativ=Path('interal641/kaikki/ru.gz'); pin=digest(nativ); assert pin=='86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'
seen={w:[] for w in ev}; needles=[w.encode() for w in ev]
for n,l in enumerate(gzip.open(nativ,'rb'),1):
 if not any(w in l for w in needles):continue
 d=json.loads(l); w=d.get('word'); g=[s['glosses'] for s in d.get('senses',[]) if s.get('glosses') and not s.get('form_of') and not s.get('alt_of')]
 if w in ev and d.get('lang_code')=='ru' and g:seen[w].append((n,hashlib.sha256(l).hexdigest(),d,g))
for r in allrows:
 w=r['word']
 if w not in ev:continue
 n,dig,archive,sense,rus_slots=ev[w]
 nl,hh,x,g=seen[w][0]
 assert len(seen[w])==1 and nl==n and hh==dig and x['pos']=='noun' and not x.get('etymology_number') and [sense] in g
 if r['reason']=='other_original_tag_or_case':
  assert 'ruwac.' in r['source'] and r['st']=='documented_ruwac_tag_rows'
  eligible=[p for p in r['q'] if p[2] in RUWAC_CORPUS_TAGS]
  assert len(eligible)==1 and {p[2] for p in r['q'] if p not in eligible}=={'-'}
 else:
  assert r['reason']=='no_exact_archive_gloss' and r['st']=='all_literal_positive_rows'
  eligible=r['q']
 assert len(eligible)==1 and eligible[0][1]==w and len(r['d'])==1 and all(r['d'][0]['exact_sense_slots'][s][0]==s for s in rus_slots)
 k='rnc' if 'rnc' in r['source'] else 'ruwac'; s=SOURCES[k];i=r['lexeme'];sid=r['source'];q=eligible[0];assert q[2]==s['tags']['noun']
 assert r['mp']==[[w,'NOUN']]
 v=float(rounded_ipm(q[3],s['denominator']))
 assert c.execute("select ipm_lower,ipm_upper,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?",(i,sid)).fetchone()==(0,v,None)
 bind=c.execute('select m.id,m.sense_id,m.family,m.payload,o.scope,r.protected from membership m join binding b on m.id=b.membership_id left join residual r on r.id=m.id left join owner_model_resolution o on o.scope=m.id where m.lexeme_id=? order by m.id',(i,)).fetchall()
 assert str(r['scope_gloss'][0][1])==archive and len(bind)==1 and not any(b[4] or b[5] for b in bind)
 sh=json.loads(c.execute("select payload from ipm_source where id=?",(sid,)).fetchone()[0])['lock']['sha256']
 dct=r['d'][0];assert dct['pos']=='noun' and dct['etymology_count']==1 and not dct['homonym_marker']
 out.append(dict(lexeme=i,language='ru',word=w,source=sid,raw_sha256=s['sha256'],source_sha256=sh,IPM=[v,v],raw_lines=eligible,denominator=s['denominator'],dictionary=dct,source_original_scope=bind[0][0],archive_gloss=archive,open_corpora=dict(normal_form=w,POS='NOUN',dictionary_ledger='ru-opencorpora-dict-lock.json'),publisher=SOURCE_PAGE,scope='verified_lexeme_not_sense',sense_IPM_certified=False,archived_bindings=[dict(scope=s,sense_locator=t,family=f) for s,t,f,*_ in bind],independent_native_verified=dict(line=n,line_sha256=dig,source_sha256=pin,gloss=sense,local_source_gloss_slots=rus_slots),raw_full_same_case_and_folded_roster=r['q'],excluded_raw_rows=[p for p in r['q'] if p not in eligible],original_reconciliation=r['st'],evidence_id='stage643-sharoff-189-exact:'+i+':'+sid))
assert len(out)==6
target=O/'ru189-exact-final-six.jsonl.gz';target.write_bytes(gzip.compress(''.join(canon(row)+'\n' for row in sorted(out,key=lambda r:(r['lexeme'],r['source']))).encode(),mtime=0))
print(digest(target),[(r['word'],r['source'],r['IPM']) for r in out])
