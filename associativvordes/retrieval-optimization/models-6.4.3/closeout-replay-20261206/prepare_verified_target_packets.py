#!/usr/bin/env python3
"""Build sealed, offline research packets and separate diagnostic drafts; never score or contact providers."""
import argparse, collections as C, csv, gzip, hashlib, json, os, re, sqlite3, sys
import unicodedata as U
from pathlib import Path
from xml.etree import ElementTree as X
from zipfile import ZipFile

P=argparse.ArgumentParser()
for n in ('replay','owner','libs','method','repository','contract','out'):
    P.add_argument('--'+n,type=Path,required=True)
a=P.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(a.contract.parent))
from association_offline_contract import canon, seal, QWEN, METHOD
def sha(f):
    with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def nfc(s):return U.normalize('NFC',s.strip()).lower()
def valid(*strings):return all(isinstance(s,str) and bool(s.strip()) for s in strings)
def j(p):return json.loads(p.read_bytes())
def rows(p):
    with gzip.open(p,'rt') as f:yield from map(json.loads,f)
def enc(x):return (canon(x)+'\n').encode()
def pack(p,items):
    with p.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
        for v in items:g.write(enc(v))
PIN={
 'index':(a.replay/'index.sqlite','3a55ae3b6cd0e3e95997d4ccb0139117570b0931476677662ecd6129944ec5d4'),
 'rank':(a.replay/'rank/model-audit.jsonl.gz','83c6b4a888d47db696fd24d2fa1d583be36c3c8c9d9a77d41421275560f89699'),
 'owner':(a.owner,'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'),
 'method':(a.method,'b782d8a69c2da4e6f763ba15e02a619f2cf11d54b1e22d1265a48e277ed842ea'),
 'offline_translation_cache':(a.repository/'associativvordes/js/target-meaning-translator.js','6bfa1be7888a6c35eaa0dd7b7ef8ef0727bc7314ba855969a297d347a4eb3b3f'),
 'inter_approved_pilot_code':(a.contract.parent/'prepare_inter_pilot_pairs.py',None),
 'contract':(a.contract,None),
}
dig={k:sha(f) for k,(f,p) in PIN.items()}
assert all(p is None or dig[k]==p for k,(f,p) in PIN.items())
rank_receipt=j(a.replay/'rank/receipt.json')
assert rank_receipt['inputs']['index']==dig['index'] and rank_receipt['output_sha256'][PIN['rank'][0].name]==dig['rank']
assert QWEN=='qwen3-235b-a22b-fp8'
langs=('en','de','fr','es','it','ru')
with ZipFile(a.method) as z:
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    docx=X.fromstring(z.read('word/document.xml'))
    para=[''.join(t.text or '' for t in p.findall('.//w:t',ns)) for p in docx.findall('.//w:p',ns)]
assert 'SWOW' in para[530] and METHOD in para[537] and QWEN.upper() in para[512].upper()
b,c=map(db,(a.owner,PIN['index'][0]))
meta={}
for id,form,target,kind,p in b.execute("select id,form,meaning,kind,payload from query_metadata where origin='archive_metadata'"):
    if id.startswith('et11:element:'):meta[id.replace(':element:',':family:')]=(id,form,target,kind,json.loads(p))
cache_js=PIN['offline_translation_cache'][0].read_text()
maps={}
for const,target in (('OTHER','другой'),('RULE','правило'),('SUN','солнце')):
    m=re.search(r'const '+const+r'_TRANSLATIONS = Object\.freeze\(\{ ([^{}]+) \}\);',cache_js)
    assert m and f"'ru:{target}': {const}_TRANSLATIONS" in cache_js
    maps[target]=dict(re.findall(r"([a-z]+): '([^']+)'",m[1]))
    assert set(maps[target])==set(langs) and maps[target]['ru']==target
targets={}
for fam,(e,f,target,kind,d) in meta.items():
    if target in maps and (f,target) in {('alter','другой'),('regul','правило')}:
        tdict=maps[target]
        mapsource={'type':'repository_exact_offline_cache_for_literal_meaning','source_file_sha256':dig['offline_translation_cache'],'meaning_key':'ru:'+target}
    elif fam=='et11:family:inter':
        assert f=='inter' and target=='между'
        tdict={'en':'between','de':'zwischen','es':'entre','ru':'между'}
        src=PIN['inter_approved_pilot_code'][0].read_text()
        assert all(f'"{k}":("{tdict[k]}"' in src for k in ('en','de','es'))
        mapsource={'type':'existing_exact_methodology_preposition_pilot','source_file_sha256':dig['inter_approved_pilot_code'],
                   'target_source_file_sha256':dig['method']}
        target='между (предлог: пространственное или взаимное отношение между сущностями)'
        assert target in src
    else:continue
    targets[fam]={'family':fam,'form':f,'target_meaning':target,'target_type':'preposition' if f=='inter' else 'root',
                  'archive_metadata_id':e,'archive_metadata_locator':d.get('locator'),'cue_source':mapsource,'cue_lexemes':tdict}
assert set(targets)=={'et11:family:inter','et11:family:regul','et11:family:alter'}
assert not any(v[2]=='солнце' for v in meta.values())
archive={}
for scope,f,l,w,x,s,role,status,p in b.execute('SELECT id,family,language,word,lexeme_id,sense_id,role,status,payload FROM archival_diagnostic'):
    d=json.loads(p)
    archive[scope]=(f,l,w,x,s,role,status,d)
details=C.defaultdict(list); bases=C.defaultdict(list); intakes={id:json.loads(p) for id,p in c.execute('SELECT id,payload FROM intake_identity')}
for scope,v in archive.items():
    f,l,w,x,s,role,status,d=v
    if role=='base':bases[f,l].append(dict(scope=scope,word=w,sense_id=s,gloss=d.get('gloss'),status=status))
def choose_reading(scope,f,l,w,x,s,d):
    old=archive.get(scope)
    if old and old[:5]==(f,l,w,x,s):
        p=old[-1]; g=p.get('gloss')
        if valid(g):
            return g,{'type':'archive_exact_scope_sense_gloss_as_in_inter_pilot','archive_status':old[6],
                      'archive_payload_sha256':hashlib.sha256(canon(p).encode()).hexdigest(),'archive_locator':p['locator'],
                      'no_reinterpretation_of_gloss':True}
    it=intakes.get(scope)
    if it and (it['family'],it['language'],it['word'],it['lexeme_id'],it['sense_id'])==(f,l,w,x,s):
        p=((d.get('source') or {}).get('published_binding') or {})
        g=p.get('exact_source_reading'); loc=p.get('source_locus')
        if valid(g) and loc and (p.get('id',p.get('scope')),p.get('family'),p.get('language'),p.get('word'),p.get('lexeme_id'),p.get('sense_id'))==(scope,f,l,w,x,s) and loc in it.get('source_loci',[]):
            return g,{'type':'frozen_intake_exact_published_article_slot','source_locus':loc,'intake_decision':it['decision_id'],'source_packet':p.get('_packet'),
                     'part_of_speech':it.get('pos')}
    return None,None
for z in c.execute('SELECT m.id,m.family,m.language,l.word,m.lexeme_id,m.sense_id,b.model_id,b.typed_frequency,b.F_lower,b.F_upper,m.payload FROM membership m JOIN lexical_identity l ON l.id=m.lexeme_id JOIN binding b ON b.membership_id=m.id'):
    scope,f,l,w,x,s,m,typed,lo,up,p=z
    details[f,l,m,x].append(z)
protected={scope for scope, in c.execute('SELECT id FROM residual WHERE protected=1')}
protected.update(scope for scope, in c.execute('SELECT scope FROM owner_model_resolution WHERE status NOT IN("documented","base_confirmed")'))
stats=C.Counter(); byfamily=C.defaultdict(C.Counter); mass=[]; ready=[]
for z in rows(PIN['rank'][0]):
    x=z['admitted_finite_winner']
    if not x:continue
    f,l,m=z['family'],z['language'],z['model']
    stats['admitted_finite_winners']+=1; byfamily[f]['admitted_finite_winner_models']+=1
    ds=details[f,l,m,x]
    assert ds
    if len(ds)!=1:
        stats['held_multiple_or_unresolved_senses']+=1; continue
    sc,_,_,w,_,s,_,typed,lo,up,p=ds[0]
    if sc in protected:
        stats['held_protected_scope']+=1;continue
    if not typed:
        stats['held_no_typed_frequency']+=1;continue
    g,ev=choose_reading(sc,f,l,w,x,s,json.loads(p))
    if not g:
        stats['held_no_verbatim_verified_sense_gloss']+=1;continue
    stats['exact_derivative_sense_inputs']+=1
    selected={'family':f,'language':l,'model':m,'scope':sc,'lemma':w,'lexeme_id':x,'sense_id':s,
              'gloss_verbatim':g,'reading_provenance':ev,'conditional_frequency':z['finite_F'],
              'archival_target_label':meta[f][2] if f in meta else None,
              'target_gate':'review_required_exact_target_sense_and_native_cue' if f not in targets else 'offline_source_target_bound',
              'archival_direct_base_diagnostic_count':len(bases[f,l]),'submit_authorized':False}
    mass.append(selected)
    byfamily[f]['exact_derivative_sense_inputs']+=1
    if f in targets:ready.append(selected)
files={
 'en':('en',('strength.SWOW-EN.R1.20180827.csv','55afc854d584bb8a4c5c81ef104689e1e961b16d60ae26012ec8698d20703881'),('strength.SWOW-EN.R123.20180827.csv','eaa91d6fffbd79605f21d7e30d8cecbe39de7602493635188e9aa57381078073')),
 'de':('de',('strength.SWOW-DE.2025.R1.csv','adc5e67c0cd0528e7e2b6c1606849eb4184cb77cba5d8c3f0748c6aed9cd50d9'),('strength.SWOW-DE.2025.R123.csv','06d348a36bd4aaa5a283d1ad040df832596f1b0c580031955d36e20a576a745d')),
 'es':('es-rp',('strength.SWOWRP.R1.20220426.csv','0a05b537f47d51f9011322c7b328e9f3e388b88dce5bed86182123da453d2ee9'),('strength.SWOWRP.R123.20220426.csv','5d40fd8b1d47ddf266294be1b6c3d74f6ba7c15c8b66d4629082a3c0a322f48c')),
}
cues=C.defaultdict(set)
for u in ready:
    f,l,w=u['family'],u['language'],u['lemma']; t=targets[f]['cue_lexemes'].get(l)
    if l in files and t and nfc(t)!=nfc(w):
        cues[l].update([(nfc(w),nfc(t)),(nfc(t),nfc(w))])
swow={}; source_receipt={}
def empty(state,label):
    return {'state':state,'source_version':label,'loci':[],'R1':None,'R123':None}
for l,pairs in sorted(cues.items()):
    d,*parts=files[l]; seen=C.defaultdict(dict); names=[]
    for kind,(name,pin) in zip(('R1','R123'),parts):
        src=a.repository/'associativvordes/swow_association_strength'/d/name
        assert sha(src)==pin
        names.append(name); source_receipt[name]=pin
        with src.open(encoding='utf-8-sig',newline='') as v:
            first=v.readline(); delim='\t' if '\t' in first else ',';v.seek(0)
            reader=csv.DictReader(v,delimiter=delim)
            assert {'cue','response',kind}<=set(reader.fieldnames)
            for i,row in enumerate(reader,2):
                k=nfc(row['cue']),nfc(row['response'])
                if k not in pairs:continue
                if kind in seen[k]:raise ValueError(f'normalized duplicate: {l}: {k}')
                seen[k][kind]=int(row[kind]),f'{name}:{i}'
    for key in pairs:
        matches=seen.get(key,{})
        version='; '.join(names)
        if not matches:
            swow[l,*key]=empty('pair_not_observed',version)
        else:
            assert 'R123' in matches
            swow[l,*key]={'state':'attested' if matches['R123'][0] else 'observed_zero','source_version':version,'loci':[m[1] for m in matches.values()],
                           'R1':matches.get('R1',(0,None))[0],'R123':matches['R123'][0]}
finished=[]; directgate=C.Counter(); swowstat=C.Counter()
for r in ready:
    f,l,w=r['family'],r['language'],r['lemma']; target=targets[f]; t=target['cue_lexemes'].get(l)
    if l not in files: no='no approved same-language SWOW file'
    elif not t:no='no approved exact target cue for this language'
    elif nfc(t)==nfc(w):no='target cue identical to derivative lemma; pair not used'
    else:no=None
    evidence= {k:empty('source_unavailable',no) for k in ('derivative_to_target','target_to_derivative')} if no else {
        'derivative_to_target':swow[l,nfc(w),nfc(t)],'target_to_derivative':swow[l,nfc(t),nfc(w)]}
    for direction,v in evidence.items():swowstat[(direction,v['state'])]+=1
    extra=bases[f,l]
    direct='not_applicable_preposition' if target['target_type']=='preposition' else ('unverified_existing_archive_direct_base_candidate' if extra else 'no_archived_base_not_proof_of_no_normative_direct_correspondence')
    directgate[direct]+=1; byfamily[f]['sealed_offline_prototypes']+=1
    ready_to_send=False
    case=dict(candidate_form=target['form'],target_meaning=target['target_meaning'],language=l,derivative=w,lexeme_id=r['lexeme_id'],
              sense_id=r['sense_id'],derivative_meaning=r['gloss_verbatim'],SWOW=evidence)
    finished.append({**r,**seal(case),'target_cue_lexeme':t,'target_binding':target,
                     'root_direct_correspondence_gate':direct,'direct_archive_candidates':extra,'submitted':False,
                     'global_certification':False,'bilingual_prompt_is_offline_only':True})
a.out.mkdir(parents=True,exist_ok=True)
mass_path=a.out/'replay157-association-input-census.jsonl.gz'
pack(mass_path,mass)
out_path=a.out/'replay157-sealed-association-offline.jsonl.gz'
pack(out_path,finished)
allcells={ (x['family'],x['language']) for x in finished}
o=j(a.replay/'association-readiness.json')
assert o['index_sha256']==dig['index']
top_wave=[]
for wave in o['optimistic_first_pruning_wave']:
    f,l=wave['family'],wave['language']
    top_wave.append({'family':f,'language':l,'archive_unsplit_target':wave['archive_target_meaning'],'authorized_exact_target_cue':targets.get(f,{}).get('cue_lexemes',{}).get(l),
                     'candidate_models_with_exact_derivative_glosses':sum(any(y['model']==x['model'] for y in mass) for x in wave['seed_candidates']),
                     'ready_for_external_A_submission':False,'separate_sense_and_root_direct_verdict_needed':True})
report={'schema':'stage643.association-offline-target-census.v1','input_sha256':dig,'qwen_exact_method_id':QWEN,'actual_A_assessments':0,'external_provider_calls':0,
        'scope_counts':dict(stats),'source_target_mappings':targets,'sealed_offline_prototypes':len(finished),'sealed_offline_family_language_cells':len(allcells),
        'by_sealed_family':{f:dict(byfamily[f]) for f in targets},'SWOW_input_hashes':source_receipt,
        'SWOW_outcome_counts':{':'.join(k):n for k,n in sorted(swowstat.items())},'root_direct_gate_counts':dict(directgate),
        'unmatched_translation_cache_keys':sorted(set(maps)-{'другой','правило'}),'first_conditional_pruning_wave':top_wave,
        'output_sha256':{out_path.name:sha(out_path),mass_path.name:sha(mass_path)},'production_acceptance':False}
(a.out/'replay157-association-input-receipt.json').write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='source_target_mappings'},ensure_ascii=False,sort_keys=True,indent=2))
