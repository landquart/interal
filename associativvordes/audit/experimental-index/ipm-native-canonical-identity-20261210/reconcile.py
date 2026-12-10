#!/usr/bin/env python3
"""Integrate the verified D240 delta and recover all eligible recorded
CORPES/LIFCACH lemma observations from their complete published inventories.

Absence is zero only within the locked publisher's annotated lemma inventory,
for a proved canonical lexical head and recorded alias set, not in natural
language or in an unobserved sense. Truncated and document-filtered sources
are excluded from the absence rule. No new sense points, membership, model
ownership, weights, or production switch.
"""
import argparse,collections as C,decimal,gzip,hashlib,importlib.util,json,math,sqlite3,sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash
import reconcile_national as rank
U=H.parent/'ipm-recovery-d182-wikiforms/replay.py'
sp=importlib.util.spec_from_file_location('full_native_upstream',U);up=importlib.util.module_from_spec(sp);sp.loader.exec_module(up)
LEDGER='stage643_ipm_full_native_and_parallel_merge_d320'
REV='d320-complete-native-annotated-inventory'
PARENT='08bad0b2fcb031f1fbbee062142bc43a91300882adf88b9bf1a17b7a5dc7d871'
PARENT_TABLE='stage643_v318_national_formation_scope_overlay'
FORMATION_LOCK='37a827f4618f9114d49c1be78946ca122038e82fcfd7a121cf881118025a7b13'
PARENT_LEDGER='stage643_ipm_full_native_and_parallel_merge_d319'
PARENT_TABLES={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',rank.POOL,*RANKS,PARENT_LEDGER,'model'}
MANIFEST='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074'
D240_PATCH='7315bd29e471a9ce70f52e063d1444579fd59d7913f35a40e57db59585363516'
D240_LOGIC='6eb56f1baea59c7a2cea2b00d47599cebe37f89edbac096246199fb1b85a3c10'
SOURCES={up.COR:('https://doi.org/10.17979/rlex.2024.30.11847',184108153),up.LIF:('https://www.sadowsky.cl/lifcach-es.html',451339902)}
D=decimal.Decimal;Q=D('.000001')
POS={'noun','verb','adj','adv'}
def load(p):return json.loads(p.read_bytes())
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def outward(v):return float(D(str(v)).quantize(Q,rounding=decimal.ROUND_CEILING))
def native_upper(n,den):return float((D(n)*1000000/den).quantize(Q,rounding=decimal.ROUND_CEILING))
def keys_for_scope(scope,wiki):
    if not scope or scope['editorial_label'] or not all(w.isalpha() for w in scope['words']):return None
    if scope['positions'] and not set(scope['positions'])<=POS:return None
    # A matched current canonical scope already proves lexical identity;
    # requiring an independently repeated extract can only test availability
    # of that extract, not the publisher's lemma inventory.
    existing_identity=bool(scope['bound'] or scope['scope_pins'])
    heads=[];forms=set(scope['words']);lexical=set(scope['words'])
    for w in scope['words']:
        r=wiki.get(('es',up.nfc(w)),[])
        good=[z for z in r if z['pos'] in POS and not z['form_of'] and
              (not scope['positions'] or z['pos'] in scope['positions'])]
        if not good and not existing_identity:return None
        for z in r:
            if z['pos'] not in POS or z['form_of']:continue
            for f in z['forms']:
                word=f.get('form','');tags=set(f.get('tags',[]))
                if tags&{'romanization','IPA','table-tags','class','inflection-template'}:continue
                if not word:continue
                # A recorded multiword spelling/alias cannot be silently reduced.
                if tags&{'alternative','alternative-form','variant','alternative-spelling'}:
                    if not word.isalpha():return None
                    lexical.add(word)
                if word.isalpha():forms.add(word)
            heads.append([z['artifact'],z['line'],z['sha256'],z['pos']])
    if not heads and not existing_identity:return None
    return dict(lexical_heads=sorted(lexical),lexical_keys=sorted({up.key(w) for w in lexical}),
                attested_forms=sorted(forms|lexical),form_keys=sorted({up.key(w) for w in forms|lexical}),
                dictionary_records=sorted(heads),scope_identity=scope,
                canonical_identity_previously_established=existing_identity,
                no_repeated_dictionary_requirement=True)
def collect_approved(a,manifest,source,keys):
    path=a.approved/source;need(sha(path)==manifest[source]['adapted_sha256'],'approved list lock')
    out=C.defaultdict(list)
    for r,o in json.loads(path.read_bytes(),parse_float=D).items():
        (w,v),=o.items()
        if up.key(w) in keys:out[up.key(w)].append([r,w,str(v)])
    return out
def run(a):
    parent=load(a.parent);manifest=load(a.manifest)
    need(parent['physical_sha256']==sha(a.base) and parent['logical_sha256']==PARENT,'D319 physical/logical receipt')
    need(sha(a.manifest)==MANIFEST,'manifest lock')
    need(sha(a.upstream/'bounds.jsonl.gz')==D240_PATCH and load(a.upstream/'parent.json')['logical_sha256']==D240_LOGIC,'D240 proof lock')
    a.out.mkdir(parents=True,exist_ok=False)
    patch={};holds=[];merged=C.Counter();proof_audit={};skips=C.Counter()
    def hold(i,s,w,why):holds.append(dict(lexeme=i,source=s,word=w,reason=why))
    with ro(a.base) as c:
        need(logical_hash(c,PARENT_TABLES)==PARENT and logical_hash(c,{PARENT_TABLE})==FORMATION_LOCK,'exact latest source and formation locks')
        need(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'base integrity')
        before=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        points=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        def current(i,s):
            return c.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm,state,language,word,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
        def scope(i,l,w):return up.proper_scope(c,i,l,w)
        with gzip.open(a.upstream/'bounds.jsonl.gz','rt',encoding='utf8') as f:
            olddelta=[json.loads(line) for line in f]
        need(len(olddelta)==5,'D240 exact packet count')
        for z in olddelta:
            i,s,l,w=(z[k] for k in ('lexeme','source','language','word'));r=current(i,s)
            need(r and r[4:6]==(l,w),'parallel canonical identity')
            if r[1] is not None:
                if r[0]>=z['new'][0] and r[1]<=z['new'][1]:merged['already_present_or_narrower']+=1
                else:hold(i,s,w,'parallel_finite_interval_requires_independent_review');merged['finite_conflict_held']+=1
                continue
            if list(r[:4])!=z['prior'] or json.loads(r[-1]).get('conflicts') or scope(i,l,w)!=z['proof']['scope_identity']:
                hold(i,s,w,'parallel_prior_scope_changed');merged['scope_change_held']+=1;continue
            z['proof']['upstream_replay']={'checkpoint':'D240','artifact':16385775713,'patch_sha256':D240_PATCH,'logical_sha256':D240_LOGIC}
            patch[i,s]=z;merged['restored']+=1
        pending=C.defaultdict(list);wanted=C.defaultdict(set)
        for i,s,l,w,lo,hi,pt,st,ev in c.execute('SELECT lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE ipm_upper IS NULL ORDER BY lexeme_id,source_id'):
            if s not in SOURCES or (i,s) in patch:continue
            need(l=='es','source language')
            if json.loads(ev).get('conflicts') or pt is not None:hold(i,s,w,'prior_evidence_conflict');continue
            z=scope(i,l,w)
            if not z:hold(i,s,w,'canonical_scope_unresolved');continue
            pending[s].append((i,s,l,w,[lo,hi,pt,st],z));wanted[l].update(up.nfc(x) for x in z['words'])
        wiki,wa=up.read_wiki(a.artifacts,wanted)
        for s,qs in sorted(pending.items()):
            spec=manifest[s];url,den=SOURCES[s]
            jobs=[]
            for i,s,l,w,prior,z in qs:
                k=keys_for_scope(z,wiki)
                if not k:hold(i,s,w,'no_locked_exact_lexical_head_or_alias_scope');continue
                jobs.append((i,s,l,w,prior,k))
            keys=set().union(*(set(k['form_keys']) for *_,k in jobs))
            approved=collect_approved(a,manifest,s,keys)
            raw=up.raw_member(a.artifacts,spec)
            if s==up.COR:
                heads,parents,frows,invalid,info=up.corpes(raw,keys)
            else:rows,info=up.lifcach(raw,keys)
            proof_audit[s]={**info,'source_documentation':url,'source_sha256':spec['sha256'],
                'denominator':den,'licensed_source_data_not_redistributed':True,'native_annotation_not_context_gold':True}
            for i,s,l,w,prior,k in jobs:
                formkeys=k['form_keys'];lexkeys=k['lexical_keys']
                obs=c.execute('SELECT payload FROM stage643_ipm_rescan WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
                if not obs or load_observation(obs[0],spec) is None:hold(i,s,w,'missing_locked_approved_observation');continue
                ob=load_observation(obs[0],spec)
                ars=sorted({tuple(r):r for x in formkeys for r in approved.get(x,[])}.values())
                av=sum((D(r[2]) for r in ars),D(0))
                if s==up.COR:
                    ids=set().union(*(parents.get(x,set()) for x in formkeys))
                    if ids&invalid:hold(i,s,w,'CORPES_parent_sum_not_exact');continue
                    native=[heads[j] for j in sorted(ids)]
                    matched_forms=[r for x in formkeys for r in frows.get(x,[])]
                    count=sum(r[4] for r in native)
                else:
                    native=sorted({r[0]:r for x in formkeys for r in rows.get(x,[])}.values())
                    matched_forms=[];count=sum(r[3] for r in native)
                if count==0:
                    if prior[0]!=0 or ars or ob.get('exact_rows') or ob.get('variant_rows'):
                        hold(i,s,w,'positive_prior_or_approved_observation_prevents_zero');continue
                    # Exact absence in a complete publisher lemma inventory.
                    # Checking all recorded forms as well is extra conservative,
                    # not a claim that the dictionary supplies every possible form.
                    cap=0.;kind='full_published_native_annotated_lemma_absence'
                else:
                    cap=max(native_upper(count,den),outward(av))
                    if cap<prior[0]:
                        hold(i,s,w,'native_envelope_below_prior_lower');continue
                    kind='full_published_native_annotated_lemma_and_recorded_form_envelope'
                proof=dict(kind=kind,source_documentation=url,complete_published_annotated_inventory=True,
                    source_native_recorded_scope_only=True,not_true_corpus_token_or_sense_certification=True,sense_IPM_certified=False,
                    scope_identity=k['scope_identity'],dictionary_head_evidence=k,native_rows=native,matching_form_rows=matched_forms,
                    native_count=count,denominator=den,approved_rows=ars,source_census=proof_audit[s])
                patch[i,s]=dict(lexeme=i,source=s,language=l,word=w,prior=prior,new=[prior[0],cap,None],
                    state=kind,revision=REV,approved_sha256=spec['adapted_sha256'],original_sha256=spec['sha256'],proof=proof)
        cfg={s:h for s,h in c.execute('SELECT id,sha256 FROM ipm_source')}
        for (i,s),z in patch.items():
            r=current(i,s);need(list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']) and not json.loads(r[-1]).get('conflicts'),'exact immutable source row')
            need(cfg[s]==z['approved_sha256']==manifest[s]['adapted_sha256'] and z['original_sha256']==manifest[s]['sha256'],'source lock')
            need(z['new'][0]==r[0] and r[1] is None and z['new'][1]>=r[0] and z['new'][2] is None,'interval narrowing only')
    rows=[patch[k] for k in sorted(patch)]
    need(rows,'no new verified source corrections')
    f=a.out/'bounds.jsonl.gz'
    with f.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for z in rows:g.write((J(z)+'\n').encode())
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=MANIFEST,correction_sha256=sha(f),
        corrections=len(rows),sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in rows).items())},
        source_audits=proof_audit,dictionary_extracts=wa,parallel_delta=dict(merged),
        state_census=dict(C.Counter(z['state'] for z in rows)),held_reason_census=dict(C.Counter(z['reason'] for z in holds)),
        complete=False,global_certified=False)
    ap=a.out/'source-audit.json';ap.write_text(J(audit)+'\n');(a.out/'held.json').write_text(J(holds)+'\n')
    print('D320_AUDIT',J({k:v for k,v in audit.items() if k not in ('source_audits','dictionary_extracts')}),flush=True)
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==MANIFEST,'audit lock')
    def rc(z,r,cfg,m,au,db):
        need(z==patch[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']) and not json.loads(r[-1]).get('conflicts'),'exact source patch')
        need(up.proper_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'] and cfg[z['source']]['sha256']==z['approved_sha256'],'canonical scope lock')
    dst=a.out/'D320.sqlite'
    rr=apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==before-len(rows) and rr['corrected_pairs']==len(rows) and rr['source_points']==points and rr['legacy_F_recomputed_without_source_changes']==0,'source-only regression guard')
    rank.LEDGER=LEDGER;rank.LANG={'es','fr'}
    stats,mirrors,legacy,digest=rank.reconcile_rank_scope(a.base,dst,{z['lexeme'] for z in rows})
    with ro(dst) as c:
        need(logical_hash(c,{PARENT_TABLE})==FORMATION_LOCK,'latest formation evidence preserved')
        totals={t:c.execute(f'SELECT count(*) FROM {rank.POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
        for t in RANKS:need(totals[t]>=parent['scoped_winner_totals'][t],'prior rank preservation')
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in c.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
        need(sum(z['unknown'] for z in rem)==before-len(rows),'residual invariant')
        need(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'integrity')
    out=dict(checkpoint='D320',physical_sha256=sha(dst),logical_sha256=digest,parent_logical_sha256=PARENT,
        source_interval_updates=len(rows),unknown_before=before,unknown_after=before-len(rows),source_points=points,source_pairs=rr['source_pairs'],
        scoped_winner_totals=totals,rank_status=stats,model_mirrors=mirrors,legacy_mirrors=legacy,
        state_census=audit['state_census'],by_language=dict(C.Counter(z['language'] for z in rows)),parallel_delta=dict(merged),
        remaining=rem,held_reason_census=audit['held_reason_census'],complete=False,global_certified=False,
        integrity_check='ok',foreign_key_check='ok',production_changed=False)
    for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(out)+'\n')
    print('D320_SUMMARY',J(out),flush=True)
def load_observation(raw,spec):
    x=json.loads(raw)
    return x if x.get('source_sha256')==spec['adapted_sha256'] else None
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','upstream','manifest','approved','artifacts','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
