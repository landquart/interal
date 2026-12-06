#!/usr/bin/env python3
"""Exact remaining first-formation adjudication, immutable prior review and F-only affected rank.
Research projection only. No owner changes, no IPM estimation or transfer.
"""
import argparse,collections,gzip,hashlib,json,sqlite3,sys,itertools
from pathlib import Path

def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def psha(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def read(p):return list(map(json.loads,gzip.open(p,'rt')))
def write(p,rs):p.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in rs).encode(),mtime=0))
def ro(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
# Each source statement refers to a particular article or pinned earlier packet.
SPECS={
 '11254':('strig:es:prefix:together:con','con-',['stringere','constringere','constreñir'],[
 ('https://dle.rae.es/constre%C3%B1ir','Latin constringere; sense of compelling someone.'),('https://lalengua.es/d/calandrelli/constrictura','Historical analysis con + stringere.'),('https://stel.ub.edu/diccaxv/dictionary/ViewLema/5883','Historical Latin relation to stringere.')], 'Explicit prefixed verb with exact coercive sense; later Spanish sound change does not add another formative.'),
 '11257':('strig:es:latin-pivot:strictus-lexicalized-adjective','-t-:lexicalized_adjective',['stringere','strictus','estrecho','estrechar'],[
 ('https://stel.ub.edu/diccaxv/dictionary/ViewLema/24429','Derived from estrecho, from Latin STRICTUM, participle of STRINGERE.'),('https://dle.rae.es/estrechar','Derived from estrecho.'),('https://lalengua.es/d/calandrelli/estrecho','Latin strictus/strictum adjective, historical derivation.')], 'The independently lexicalized adjective estrecho has its own meaning, narrow; the verb estrechar is derived from that adjective. The participle is thus not counted merely for its grammatical form. No separate first -ar model.'),
 '11000':('spec:fr:latin-pivot:specto','spectare_frequentative_from_specere',['specere','spectare','spect-','rétrospectif'],[
 ('https://www.dictionnaire-academie.fr/article/A9R2313','Explicit spect- from Latin spectare in composition.'),('https://www.larousse.fr/dictionnaires/francais/r%C3%A9trospectif/68998','Etymological relation to spectare.'),('https://www.cnrtl.fr/etymologie/r%C3%A9trospectif','Latin spect- radical in composition.')], 'The specified spectare stem is a documented lexical formation from specere; retro- is added to that stem. Generic reference to spect- does not establish a competing direct formation from specere.'),
 '5350':('hetero:es:native-compound:onym','onoma:lexical_compound',['heteros','heteronymos / heteronym','heterónimo'],[
 ('https://dle.rae.es/heter%C3%B3nimo','Greek heteronymos as etymon of the Spanish form; this does not establish the archived technical sense.'),('source-search-planning/es-heteronym-5350-conditional.json.gz','Pinned exact Spanish technical usage and English adaptation, with English witness scope 5323.')], 'Both documented transmission hypotheses use the same lexical component onym, name. Semantic calquing does not introduce a new word-formation model, and the exact technical sense was independently attested in the pinned source.'),
 '1357':('fac:it:latin-pivot:facsimile','simile:lexical_compound',['facere','fac simile / factum simile','facsimile'],[
 ('https://www.treccani.it/enciclopedia/facsimile-o-facsimili_%28La-grammatica-italiana%29/','Compound fac and substantivized simile.'),('https://it.wiktionary.org/wiki/facsimile','Exact adjective gloss fatto a somiglianza; Latin factum simile.'),('https://sapere.virgilio.it/parole/sinonimi-e-contrari/facsimile','Records the same adjectival reading; derivative source, not a second independent etymological witness.')], 'The exact archived adjective is explicitly documented. Fac versus factum differs by grammatical form of facere, not by an additional lexical formative. Both analyses have the same compounding partner simile. The earlier POS/frequency limitation remains; no noun counts are transferred.'),
 '10756':('simil:it:latin-pivot:fac-simile','fac:lexical_compound',['similis','fac simile / factum simile','facsimile'],[
 ('https://www.treccani.it/enciclopedia/facsimile-o-facsimili_%28La-grammatica-italiana%29/','Compound fac and substantivized simile.'),('https://it.wiktionary.org/wiki/facsimile','Exact adjective gloss fatto a somiglianza; Latin factum simile.'),('https://sapere.virgilio.it/parole/sinonimi-e-contrari/facsimile','Same adjectival reading, not independent evidence.')], 'Same documented compound from the other family perspective, with facere as the lexical partner. No POS or IPM transfer from noun to adjective.'),
 '067db47e':('tend:es:latin-pivot:tendo-tendinis','tendo, tendinis',['tendere','Medieval Latin tendo/tendinis','tendinosus','tendinoso'],[
 ('https://dicciomed.usal.es/lexema/tendon_1990','Latin anatomical stem tendin- specifically identified in Spanish tendinoso.'),('https://lalengua.es/palabra/tendinoso','Historical entries identify low Latin tendo, tendinis; Terreros has tendinosus; exact anatomy gloss.'),('https://dle.rae.es/tendinoso','Exact anatomical adjective sense 1 or 2.'),('https://dicbio.fflch.usp.br/consulta/tendinoso/','Latin scientific tendinosus documented in 1586; corroboration of historical Latin form, not a Spanish donor proof.')], 'The explicit Spanish learned Latin etymology and the documented inflected stem tendin- support the anatomical noun pivot. A proposed native -ón model has no direct historical proof for this adjective beyond the disputed ancestry of tendón; the prior proposal is retained.'),
 '110cb91a':('tend:es:latin-pivot:tendo-tendinis','tendo, tendinis',['tendere','Medieval Latin tendo/tendinis','tendinosus','tendinoso'],[
 ('https://dicciomed.usal.es/lexema/tendon_1990','Latin anatomical stem tendin- specifically identified in Spanish tendinoso.'),('https://lalengua.es/palabra/tendinoso','Historical direct low Latin etymology and Latin adjective tendinosus.'),('https://dle.rae.es/tendinoso','Both exact anatomical adjective senses.'),('https://dicbio.fflch.usp.br/consulta/tendinoso/','Historical scientific Latin adjective; corroboration, not independent Spanish direction.')], 'Same historical adjective for the separate anatomical sense; no duplication of a model or frequency record.'),
 '6743':('lumin:es:technical-suffix:state:-escenz','-escenz',['lumin-','Luminescenz (1888)','luminiscencia (1890)'],[
 ('https://doi.org/10.1002/andp.18882700703','Original 1888 coinage of the noun.'),('source-search-planning/es-luminiscencia-6743-primary-transmission-fingerprint.json.gz','Pinned visual and textual proof: exact Spanish 1890 noun, matched sequence of named subtypes; adjective is mentioned later.'),('https://dle.rae.es/luminiscencia','Competing modern adjective-first account retained.')], 'Earliest exact Spanish technical noun demonstrably carries the original noun naming, irrespective of intermediary language. There is no separate attested later sense or second coinage in the exact record. Select historically evidenced first formative over the later dictionary decomposition; do not claim unique immediate donor.'),
 'f77a274b':('sal:es:native-compound:preso','preso:lexical_compound',['sal','salpreso','salpresar'],[
 ('https://doi.org/10.3989/rfe.2016.04','Rolf Eberenz (2016), RFE 96(1), pp.100–101 and note 10: older salpreso, sal + preso; later salpresar, explicitly argues against salspersus.'),('https://lalengua.es/d/autoridades/salpresar','Historical preserve/season-with-salt sense.'),('https://dle.rae.es/salpreso','Competing reconstruction retained in provenance.')], 'Specialist historical study explicitly argues for a dated compound preceding the verb and against the competing reconstructed Latin etymon. Use the supported historical formation, not the later -ar as first.'),
}
# Model-layer conclusions that must NOT alter owner-protected scopes or their membership state.
OVERLAY={
 '828':('protected_model_documented','stage643:model:sent:en:latin-pivot:sensus','sensus_deverbal_perception_noun',[
 ('https://www.collinsdictionary.com/dictionary/english/sensory','English sense + -ory or Latin sensorius from sentire.'),('https://www.etymonline.com/word/sensory','Latin sensorius from sensus; exact sensory meaning.'),('https://theodora.com/medical_dictionary/sensory_series.html','Medical etymology explicitly gives Latin sensorius from sensus, sense.')], 'Both the sense-noun route and the explicit sensorius-from-sensus account identify the same lexical noun pivot; short sentire etymology omits the intermediate. No independent exact evidence for sensor + y. Preserve owner hold and old alternatives; no binding.'),
 '10432':('documented_no_active_model_identity_mismatch',None,None,[('https://dle.rae.es/secante','Separate secante articles: drying from secar vs cutting from secare.')], 'Exact archived meaning Séchant belongs to the drying lexeme, not the cutting lexeme. This resolves model eligibility for this scope only; frozen membership is preserved for owner reconciliation.'),
 '61edb38a':('documented_no_active_model_identity_mismatch',None,None,[('https://dle.rae.es/pacense','Different demonym entries, including Salvadoran department La Paz.'),('closeout-replay-20261206/es-tail-coverage-v2.jsonl.gz','Pinned exact archive/source entity mismatch and local lexical evidence.')], 'Frozen geography identifies the wrong entity. Model -ense is documented for corrected department-name referent, not this erroneous scope. No owner edit or new membership. Preserve corrected-entity counterfactual.'),
 'fd9f7d1e':('documented_no_active_model_identity_mismatch',None,None,[('https://dle.rae.es/pace%C3%B1o','Correct department La Paz demonym.'),('closeout-replay-20261206/es-tail-coverage-v2.jsonl.gz','Pinned exact archive/source entity mismatch; local lexicographer distinguishes Zacatecoluca.')], 'Exact incorrect referent must not be used for a model binding. -eño remains available only for corrected department-name identity. No owner edit.'),
}
from resolve_58_additional import SPECS as EXTRA_SPECS, OVERLAY as EXTRA_OVERLAY
SPECS.update(EXTRA_SPECS);OVERLAY.update(EXTRA_OVERLAY)
OPEN={'documented_model_owner_gate_retained','documented_preferred_conditional','documented_historical_alternatives','source_identity_discrepancy','documented_heritage_disagreement'}
def run(a):
 assert sha(a.index)=='9b02805e374844e10344ae7ed82eaf33f84338ad3fd1ceab0e52ab2182427f32'
 assert sha(a.review)=='3a14ddf454757cbf6eab2b8f9b51be07505280d8ac8dd9fd6672fd26e767e9b0'
 assert sha(a.rank)=='0dd9aee6d62b974ec68e1cebd0ab07f22f38d6d4dafd15ea682b83cdcc32f95d'
 sys.path.insert(0,str(a.engine));from apply_stage643_verified_increment import run as apply,bridge_registry,payload_sha
 a.out.mkdir();s=ro(a.index);owner=ro(a.owner);prior={x['scope']:x for x in read(a.review)};q={x['id']:x for x in read(a.queue)};remaining={i:x for i,x in prior.items() if x['status'] in OPEN};assert len(remaining)==58
 lookup={i.split(':')[-1][:8]:i for i in remaining};assert len(lookup)==58
 # Validate pinned prior evidence if path exists and hash is declared.
 for x in remaining.values():
  for ref in x['source_evidence']:
   if isinstance(ref,dict) and 'path' in ref and 'sha256' in ref:
    p=a.engine/'closeout-replay-20261206'/ref['path'];
    if not p.is_file():p=a.engine/ref['path']
    if p.is_file():assert sha(p)==ref['sha256'],p
 bridges=bridge_registry();packet=[];ledger=[]
 for key,x in sorted(remaining.items()):
  short=key.split(':')[-1][:8]
  if short in SPECS:
   model,comp,chain,sources,reason=SPECS[short];mid='stage643:model:'+model;e=q[key];assert not e['protected']
   if key.startswith('s642:'):ident=json.loads(s.execute('select payload from intake_identity where id=?',(key,)).fetchone()[0]);proof={'exact_frozen_article_loci':ident['source_loci'],'intake_decision_id':ident['decision_id'],'intake_evidence_ids':ident['evidence_ids']}
   else:
    ident=json.loads(owner.execute('select payload from archival_diagnostic where id=?',(key,)).fetchone()[0]);proof={'archive_gloss':ident['gloss'],'exact_authorized_scope_locus':ident['locator']}
    if key in bridges:
     br=bridges[key];ident=json.loads(s.execute('select payload from intake_identity where id=?',(key,)).fetchone()[0]);proof.update(archive_gloss=br['archive_gloss'],archive_locus=br['archive_locus'],intake_decision_id=br['current_decision_id'],intake_evidence_ids=br['current_evidence_ids'])
   assert ident['sense_id']==x['sense'] and ident['lexeme_id']==x['lexeme']
   proof.update(chain=chain,documentary_sources=[{'source':p,'statement':v} for p,v in sources],reason=reason,prior_review=x,alternatives_retained=True,no_frequency_transfer=True)
   row=dict(e,scope=key,sense=x['sense'],authority='reviewed_exact_recipient_reuse_v1',documented_model=mid,documented_first_component=comp,first_component_proven=True,development_only=True,membership_changed=False,frequency_transferred=False,exact_identity_payload_sha256=payload_sha(ident),proof=proof)
   packet.append(row);new=dict(x,status='documented_binding_applied',model_choices=[mid],preferred_model=mid,reason=reason,source_evidence=x['source_evidence']+proof['documentary_sources']);ledger.append({'scope':key,'status':new['status'],'previous':x,'current':new,'first_component':comp,'binding_applied':True})
  elif short in OVERLAY:
   status,mid,comp,sources,reason=OVERLAY[short];new=dict(x,status=status,model_choices=[mid] if mid else [],preferred_model=mid,reason=reason,source_evidence=x['source_evidence']+[{'source':p,'statement':v} for p,v in sources]);ledger.append({'scope':key,'status':status,'previous':x,'current':new,'first_component':comp,'binding_applied':False,'owner_and_membership_unchanged':True})
  else:ledger.append({'scope':key,'status':x['status'],'previous':x,'current':x,'binding_applied':False})
 assert len(ledger)==58 and len(packet)==len(SPECS)
 write(a.out/'exact-packet.jsonl.gz',packet);write(a.out/'resolution-ledger.jsonl.gz',ledger)
 (a.out/'input-receipt.json').write_text(json.dumps({'sha256':sha(a.index)})+'\n')
 apply(a.index,a.out/'input-receipt.json',a.owner,a.queue,[(sha(a.out/'exact-packet.jsonl.gz'),a.out/'exact-packet.jsonl.gz')],a.out/'increment')
 d=sqlite3.connect(a.out/'increment/index.sqlite');d.execute('pragma foreign_keys=on');d.execute('create table direct_model_review_resolution_58(scope text primary key,status text not null,payload text not null) without rowid')
 for r in ledger:
  d.execute('insert into direct_model_review_resolution_58 values(?,?,?)',(r['scope'],r['status'],canon(r)))
  if r['current']!=r['previous']:d.execute('update direct_model_review set status=?,payload=? where scope=?',(r['status'],canon(r['current']),r['scope']))
 d.commit();assert d.execute('pragma integrity_check').fetchone()==('ok',);assert not d.execute('pragma foreign_key_check').fetchall()
 # Only affected models are re-ranked. Keep old external/previous lanes and no global claim.
 old={x['model']:x for x in read(a.rank)};new={**prior,**{r['scope']:r['current'] for r in ledger}};freq={i:(w,lo,hi,bool(t)) for i,w,lo,hi,t in d.execute("select id,word,F_lower,F_upper,json_extract(payload,'$.typed_frequency') from ipm_lexeme")};bound={r['scope'] for r in packet};closed={r['scope'] for r in ledger if r['status']=='documented_no_active_model_identity_mismatch'}
 bymid=collections.defaultdict(list)
 for r in packet:bymid[r['documented_model']].append(r)
 for mid in sorted(set(old)|set(bymid)):
  if mid not in old:
   r=bymid[mid][0];old[mid]={'model':mid,'family':r['family'],'language':r['language'],'documented_candidates':[],'open_internal_competitors':[],'open_external_competitors':[],'open_prior_competitors':[],'coverage_complete':False,'captured_representative_with_previous_coverage':None}
  x=old[mid];cs={r['lexeme']:r for r in x['documented_candidates']}
  for r in bymid[mid]:
   w,lo,hi,t=freq[r['lexeme']];cs[r['lexeme']]={'lexeme':r['lexeme'],'word':w,'F':[lo,hi],'typed_frequency':t}
  floor=max((r['F'][0] for r in cs.values()),default=0);poss=sorted(i for i,r in cs.items() if r['F'][1]>=floor);win=poss[0] if len(poss)==1 else None
  internal=[r for r in x['open_internal_competitors'] if r[0] not in bound|closed and r[1]>=floor];external=[r for r in x['open_external_competitors'] if r[1]>=floor];previous=[r for r in x['open_prior_competitors'] if r[1] not in bound|closed and r[2]>=floor]
  # New models have no previous competitor census. Explicitly forbid strict/captured certification.
  strict=bool(x.get('strict_representative_within_documented_and_recorded_residual_pool')==win and win and not internal and not previous)
  capture=bool(strict and x.get('captured_representative_with_previous_coverage')==win and not external)
  x.update(documented_candidates=[cs[i] for i in sorted(cs)],possible_documented_representatives=poss,documented_representative=win,strict_representative_within_documented_and_recorded_residual_pool=win if strict else None,captured_representative_with_previous_coverage=win if capture else None,open_internal_competitors=internal,open_external_competitors=external,open_prior_competitors=previous,coverage_complete=False,frequency_bounds=[floor,max((r['F'][1] for r in cs.values()),default=0)])
  if mid in bymid:x['new_binding_competitor_coverage_requires_recheck']=True
 # Filter conditional scenarios for resolved scopes, but retain original file as historical input.
 write(a.out/'model-review.jsonl.gz',[new[i] for i in sorted(new)]);write(a.out/'F-only-representatives.jsonl.gz',[old[m] for m in sorted(old)])
 write(a.out/'remaining-58.jsonl.gz',[r['current'] for r in ledger if r['status'] in OPEN])
 # Full equality of frozen relations, including old owner and frequency rows.
 for table in ('residual','owner_model_resolution','intake_identity','archive_group','ipm_source','ipm_spelling','ipm_lexeme','ipm_lexeme_source','direct_preferred_model'):
  n=len(s.execute('pragma table_info('+table+')').fetchall());sql='select * from '+table+' order by '+','.join(map(str,range(1,n+1)))
  assert all(a==b for a,b in itertools.zip_longest(s.execute(sql),d.execute(sql),fillvalue=object())),table
 assert d.execute('select count(*) from binding').fetchone()[0]==s.execute('select count(*) from binding').fetchone()[0]+len(packet)
 counts=dict(collections.Counter(r['status'] for r in ledger));ranks={'models':len(old),'unique_documented':sum(bool(x['documented_representative']) for x in old.values()),'strict_recorded_pool':sum(bool(x['strict_representative_within_documented_and_recorded_residual_pool']) for x in old.values())};totals={t:d.execute('select count(*) from '+t).fetchone()[0] for t in ('binding','membership','model')};d.close();s.close();owner.close();receipt={'input_sha256':sha(a.index),'index_sha256':sha(a.out/'increment/index.sqlite'),'scope_counts':counts,'examined':58,'new_bindings':len(packet),'model_layer_outcomes_without_binding':len(OVERLAY),'remaining':sum(r['status'] in OPEN for r in ledger),'rank_counts':ranks,'sqlite_counts':totals,'owner_decisions_changed':0,'source_IPM_changed':0,'A_P_top5_used':False,'stage_completed':False,'packet_sha256':sha(a.out/'exact-packet.jsonl.gz'),'ledger_sha256':sha(a.out/'resolution-ledger.jsonl.gz'),'review_sha256':sha(a.out/'model-review.jsonl.gz'),'rank_sha256':sha(a.out/'F-only-representatives.jsonl.gz')};(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n');print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('index','owner','review','rank','queue','engine','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
