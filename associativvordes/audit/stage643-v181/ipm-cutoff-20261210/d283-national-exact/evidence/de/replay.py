"""German native web limits; not a new lexical/sense IPM row. No SQL writes."""
import sqlite3,json,hashlib,sys,decimal
from pathlib import Path
src,root=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='4d76701045748f60117014ec589bee3a4a412d3d2cbe55395ad346bce294b270'
D=sha(src)  # Apply pins exact parent receipt.
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from stage643_'+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
D0=decimal.Decimal; decimal.getcontext().prec=55
def up(x):return x.quantize(D0('.000000000001'),rounding=decimal.ROUND_CEILING)
def cat(x):return min(100,up(100*(1+x).ln()/D0(301).ln()))
R=('stage643_model_rank','stage643_working_rank')
A=('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')
M='stage643:model:'
Q='current_recorded_pool'
S='struct:de:latin-pivot:constructio'; L='struct:de:prefix:together:con'
W=json.loads((root/'web.json').read_bytes()); dx=json.loads((root/'dict.json').read_bytes()); DEU0=json.loads((root/'deu-observe.json').read_bytes())
assert not DEU0['source_cap_claimed'] and not DEU0['approved_producer_reproduced'] and DEU0['raw_member_SHA']=='b3f172d9ce14752852e0eaefa4c472efe73a710725c0a9bac7ad7073cf22cb3c'
assert (W['preimage_sha256'],W['denominator'],W['source_rows'],W['source_mass'],W['cleaned_sha256'],W['all_approved_rows_inverse_roundtrip_exact'])==('1618a9b61e78e191000fa4fdca96416ff9df5dbd8086a28a34ce035eb018f60c',1146309487,14793403,1627169557,'3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289',True)
assert c.execute("select sha256 from ipm_source where id='de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json'").fetchone()==(W['cleaned_sha256'],)
src_refs={
'Konstruktionswerkstoff':['https://www.iwu.fraunhofer.de/de/forschung/leistungsangebot/kompetenzen-von-a-bis-z/umformtechnik/werkstoffe-und-halbzeuge/verarbeitung-hybrider-verbundwerkstoffe.html',
 'https://publica.fraunhofer.de/entities/publication/19c8662a-efa4-4667-9dec-3d51e525db73',
 'https://www.verw.tu-dresden.de/Amtbek/PDF-Dateien/2020-02/00AB03.03.2020.pdf#page=50'],
'Partizipialkonstruktion':['https://ids-pub.bsz-bw.de/files/1352/Bungarten_Partizipialkonstruktionen_in_der_deutschen_Gegenwartssprache_1976.pdf#page=16','https://www.schule-bw.de/faecher-und-schularten/sprachen-und-literatur/griechisch/sprache/satzlehre/partizip/partizipialkonstruktionen.html'],
'metakognitiv':['https://lehrerfortbildung-bw.de/u_sprachlit/deutsch/gym/bp2016/fb12/2_fokus/1_grundl/4_meta/'],
'Koordinationsstörung':['https://klassifikationen.bfarm.de/icd-10-gm/kode-suche/htmlgm2026-vorab/block-r25-r29.htm'],
'Koordinationszahl':['https://www2.chemie.uni-erlangen.de/projects/vsc/chemie-mediziner-neu/komplexe/koordinationszahl.html']}
def census(ref):
 z,k=c.execute("select payload,id from stage643_v181_reconciled_census where json_extract(payload,'$.reference')=?", (ref,)).fetchone()
 a=json.loads(z)
 u=[]
 for it in dx:
  if it['word'].casefold()!=ref.split('\t')[0].casefold():continue
  if ref.endswith('\tnoun') and it['pos']!='noun':continue
  if ref.endswith('\tadj') and it['pos']!='adj':continue
  u.append((it['word'],it['pos'],it['line'],it['sha256'],it['forms'],[(x.get('id'),x.get('glosses')) for x in it['senses']]))
 for q in a['slots']:
  assert any(q['source'][1]==z[2] and q['source'][3]==z[3] and q['source'][-1] in [e[0] for e in z[-1]] for z in u)
 h=[]
 for pr in a['all_prior_source_roles']:
  if pr['table'] not in ('stage643_v48_exact_commercial_material_and_german_cohorts','stage643_v153_complete_typed_formation_coverage'):continue
  t=pr['table'];kk='reading' if '_v48' in t else 'reading_key'
  d,hh=p(t.removeprefix('stage643_'),f'model=? AND reference=? AND {kk}=?',(pr['model'],ref,pr['key']))
  assert hh==pr['sha256'] and not d['membership_admitted']
  h.append(dict(table=t,key=pr['key'],SHA=hh))
 if ref=='Konstruktionswerkstoff\tnoun':assert len(h)==1 and not a['slots'] and a['v181_whole_typed_model']==M+S
 return dict(id=k,SHA=H(z),slots=a['slots'],supplementary=a['supplementary_slots'],raw_exact=u,immutable_primary_proofs=h,v181_whole_typed_model=a['v181_whole_typed_model'])
def cap(w,sett,floor):
 s=W['scores'][w];b={x:[sum(y[2] for y in s['raw_rows'][x]),sum(y[2] for y in s['approved_rows'][x])] for x in s['exact_whole_and_compound_seam']}
 assert b==s['term_envelopes']
 assert sum(b[s['exact_whole_and_compound_seam'][0]])>0
 uc=sum(sum(k) for k in b.values())
 assert uc==s['broad_web_tokens']
 u=up(D0(uc)*10**6/W['denominator'])
 assert all(v[0]==0 for v in sett.values())
 dlex,= [D0(str(v[1])) for k,v in sett.items() if 'dlex' in k]
 sub,= [D0(str(v[1])) for k,v in sett.items() if 'hermit' in k]
 deu,= [v[1] for k,v in sett.items() if 'deu_' in k]; assert deu is None
 F=up((100+cat(u)+cat(sub))/3)
 remaining=3*D0(str(floor))-cat(u)-cat(sub)
 deulim= max(0,2*((remaining*D0(301).ln()/100).exp()-1)-dlex)
 return dict(F=str(F),new_web_envelope_IPM=str(u),raw_native_positive_and_archived_published_extra=b,
             original_native_orthographic_shells=s['exact_whole_and_compound_seam'],max_permissible_DEU_source_IPM_at_new_web_and_current_other_bounds_if_nonnegative=str(up(deulim)) if remaining<100 else None,
             normative_DEU_upper_remains_unknown=True,archived_source_intervals=sett,scope_sources=src_refs[w])
base,base_sha=p('owner_postroot_batch_model_split','legacy_model=?',(M+L,))
e,eh=p('owner_postroot_batch_model_split_history','legacy_model=? AND revision=?',(M+L,159))
assert base['authority']==e['authority']=='user_direct_correction' and base['exact_scope_routing']['et11:membership:11291']==M+S and not e['comparator_arrays_copied_to_children']
q0=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',('et11:membership:11291',)).fetchone()
assert q0[1]==M+S and json.loads(q0[0])['word']=='Konstruktion'
models={}
for m,mid,floor in [(M+S,11291,43.145126220660806),(M+'cogn:de:latin-pivot:cognitivus',2867,30.28997845117615),(M+'ordin:de:latin-pivot:ordino',8496,32.26592272645216)]:
 result={}
 for rt in R:
  z,rh=p(rt.removeprefix('stage643_'),'model=?',(m,)); l,lh=p(Q,'rank_table=? AND model=?',(rt,m));lex=f'et11:lexeme:{mid}'
  assert z['documented_representative']==lex and next(q for q in z['documented_candidates'] if q['lexeme']==lex)['F']==[floor,floor]
  assert l['representative_F_lower']==floor and not l['coverage_complete'] and not l['global_certified'] and not z['open_prior_competitors'] and not z['open_internal_competitors'] and all(q['F'][1]<floor for q in z['documented_candidates'] if q['lexeme']!=lex)
  if m==M+S:
   old=M+L;pi,pj=base['original_rank'][rt];ei,ej=e['original_rank'][rt]
   allold=json.loads(pj)['recorded_competitors']; owner=[base_sha,eh,H(pi),H(pj),H(ei),H(ej),H(q0[0])]
   assert json.loads(ej)['recorded_competitors']==allold and len(allold)==8 and all(x in allold for x in l['recorded_competitors'])
  else:
   old=m;allold=l['recorded_competitors'];owner=[]
  ar={};sy={}
  for t in A:
   a,ah=p(t+'_disposition','rank_table=? AND model=?',(rt,old));ar[t]=ah;assert a['recorded_competitors']==allold
   if t==A[0]:sy={x['candidate']:x['nonpoint_sources'] for x in a['external_blocker_source_intervals']}
  ca={}
  for _,ref,orig,eff in allold:
   if eff<floor:continue
   w0=ref.split('\t')[0];w,=[s for s in W['scores'] if s.casefold()==w0.casefold()]
   assert ref in sy
   if '\t' not in ref:
    assert m==M+S and any(q[1]==w+'\tnoun' for q in allold)
    ce=census(w+'\tnoun'); bare=True
   else:ce=census(ref); bare=False
   arith=cap(w,sy[ref],floor)
   ca[ref]=dict(census=ce,archived_case_variant_is_separate_comparator=bare,arithmetic=arith,
                exact_route_still_unapproved_if_missing_slots=not bool(ce['slots']))
  proof=all(D0(a['arithmetic']['F'])<D0(str(floor)) for a in ca.values())
  result[rt]=dict(archive=ar,full_original_roster=allold,live=[rh,lh],owner_archive_SHA=owner,range_proofs=ca,strict_recorded_only=proof)
 models[m]=dict(scoped_incumbent=mid,floor=floor,ranks=result)
print(json.dumps(dict(schema='interal-d281-german-struct-positive-web-caps-cogn-ordin-gates/1',source_sqlite_sha256=D,source_extracts={k:sha(root/(k+'.json')) for k in ('web','dict','deu-observe')},models=models,DEU_raw_forms_not_used_as_approved_upper=DEU0,archive_preserved=True,membership_changes=0,source_interval_changes=0,global_certified=False),sort_keys=True,ensure_ascii=False,indent=2))
