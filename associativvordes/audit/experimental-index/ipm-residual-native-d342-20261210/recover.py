#!/usr/bin/env python3
"""D342: finish native publisher head inventory rechecks and emit a precise
acquisition ledger for remaining source gaps. Never treat a document-filtered
absence as a corpus zero or substitute a different corpus. Experimental only."""
import argparse,collections as C,csv,decimal,gzip,hashlib,importlib.util,io,json,lzma,re,sqlite3,sys,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
prev=module('d340',H.parent/'ipm-residual-native-d340-20261210/recover.py')
full=module('d331',H.parent/'ipm-full-native-d331-20261210/replay.py')
rp=prev.rp;D=prev.D;J=prev.J;need=prev.need;sha=prev.sha
MAN=prev.MAN
REV='d342-native-archive-scope-envelope'
LEDGER='stage643_ipm_archive_scope_d342'
FR='fr/sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
LEX=rp.LEXIK
SIMPLE={
 'transvestite':['transvestite','transvestites'],
 'pulmonologie':['pulmonologie','pulmonologies'],
 'adrénalectomie':['adrénalectomie','adrénalectomies'],
 'plurinationalité':['plurinationalité','plurinationalités'],
 'préterintentionnel':['préterintentionnel','préterintentionnels','préterintentionnelle','préterintentionnelles']
}
SCOTS=['black-a-vised','black-a-viced','black-a-vized','black-avised','black-aviced','black-avized','blackavised','blackaviced','blackavized','black-avict','black-avist','black-a-visaged','blackavisaged']
SOURCES={
 rp.RNC:dict(reason='document_filtered_publisher_export',publisher='https://ssharoff.github.io/frqc/',required='exact historical unfiltered lemma/POS and document counts or the exact historical RNC subcorpus with tokenizer, tagger and denominator',alternative_rejected='D336 classic RNC denominator and document counts incompatible'),
 rp.LEXIQUE:dict(reason='dictionary_filtered_publisher_export',publisher='https://openlexicon.fr/datasets-info/Lexique382/Manuel_Lexique3.html',required='pre-dictionary-filter typed count inventory of the exact 218 selected 1950–2000 novels, or exact selection plus original tokenization/tagging',alternative_rejected='D340 alternate Frantext export incompatible'),
 LEX:dict(reason='head_or_documented_graphy_frequency_not_recovered',publisher='https://lexique.lectura.world/documentation',required='publisher native measured graphy inventory covering all recorded inflections and the approved release corpus, or same-release native lemma count'),
 FR:dict(reason='historical_cleaner_or_multiword_scope_incomplete',publisher='https://wacky.sslmit.unibo.it/',required='source-native contextual data or exact eligible denominator and complete documented lexical head representation'),
}
def scan_lexik(a):
    need(sha(a.forms)==prev.FORMS and sha(a.documentation)==prev.DOC,'LeXiK release lock')
    need(sha(a.unclassified)=='b6a7a54039edd15610369cb5e0468c0eddb8b605040d7df93eb217f17824979f','unclassified source lock')
    need(sha(a.multimots)=='3e3ac257fcf04bdf2de232e50b922b0a92c6d6ea476bbc2acf653f3ad2bb4452','multimots source lock')
    target={prev.nfc(x) for ff in SIMPLE.values() for x in ff}
    vrows=C.defaultdict(list);vals=C.defaultdict(set);verb=set();counts={}
    for p,expected in [(a.forms,2349919),(a.unclassified,103501)]:
        n=0
        with gzip.open(p,'rt',encoding='utf-8-sig',newline='') as f:
            for j,r in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
                n+=1;k=prev.nfc(r['ortho'])
                if r.get('id_lemme')=='abstenir#VERB':verb.add(k)
                # Full written component (every attested form of abstenir)
                # including homograph rows and unclassified graphies.
                if k in target or 'abst' in rp.key(k):
                    vals[k].add(r['freq_wikipedia']);vrows[k].append(dict(file=p.name,line=j,ortho=r['ortho'],lemma=r.get('lemme'),head=r.get('id_lemme'),ipm=r['freq_wikipedia']))
        need(n==expected,'full published '+p.name+' census');counts[p.name]=n
    multi=[]
    with gzip.open(a.multimots,'rt',encoding='utf-8-sig',newline='') as f:
        for j,r in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
            if prev.nfc(r['ortho']).replace('’',"'")=="s'abstenir":
                multi.append(dict(line=j,ortho=r['ortho'],ipm=r['freq_wikipedia'],composition=r.get('composition'),flechir=r.get('flechir')))
    reports=dict(form_census=counts,forms_sha256=sha(a.forms),unclassified_sha256=sha(a.unclassified),multimots_sha256=sha(a.multimots),documentation_sha256=sha(a.documentation),publisher_documentation=prev.LEXIK_DOC,multimots=multi)
    return vals,vrows,verb,reports
def scan_fr(a,m):
    # Reuse the exact original count-vector replay, not a new corpus.
    sys.path.insert(0,str(H.parent/'ipm-source-repair/wacky-denominators-20261210'))
    from rebuild import member_bytes,normal
    need(sha(a.frraw)==m[FR]['sha256'],'FR original archive lock')
    rows=mass=0;h=hashlib.sha256();tail=b'';hits=[]
    for ch in member_bytes(a.frraw):
        h.update(ch);lines=(tail+ch).split(b'\n');tail=lines.pop()
        for line in lines:
            nb,w=line.rstrip(b'\r').split(b'\t',1);n=int(nb)
            rows+=1;mass+=n;word=w.decode('latin1')
            if 'abst' in rp.key(normal(word)):hits.append([rows,word,n])
    need(not tail.strip() and (rows,mass,h.hexdigest())==(5182078,1613814648,'479eccca7d6848a40e3f1e4d95e9a8f9e3bd852099df022a0f76e3a8f30a09f4'),'FR raw census')
    return hits,dict(rows=rows,mass=mass,raw_sha256=sha(a.frraw),body_sha256=h.hexdigest(),historical_denominator=1290197149,raw_export_denominator=mass,historical_eligibility_reproduced=False)
def run(a):
    parent=json.loads(a.parent.read_text());m=json.loads(a.manifest.read_text())
    need(parent['checkpoint']=='D341' and sha(a.base)==parent['physical_sha256'] and sha(a.manifest)==MAN and parent['previous_experimental_unknown_upper']==765 and parent['source_interval_updates']==23 and parent['experimental_unknown_upper']==742 and parent['integrity_check']=='ok' and parent['foreign_key_check']=='ok','D341 verified parent')
    base=sha(a.base);a.out.mkdir(parents=True,exist_ok=False)
    patch={};holds=[];reports={}
    with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        rows=list(db.execute('select lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence from ipm_lexeme_source where ipm_upper is null order by source_id,lexeme_id'))
        need(len(rows)==742,'D341 residual census')
        need(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'D341 integrity')
        allobs={}
        for s,(lang,path,field,N,nheads,pin) in sorted(full.SPECS.items()):
            # Exact archive labels or documented written variants; do not
            # apply source points or declare an ambiguous spelling equivalent.
            jobs=[];wanted=set()
            for i,ss,l,w,*_ in rows:
                if ss!=s:continue
                z=rp.proper_scope(db,i,l,w)
                if z and all(full.gate(l,x) for x in z['words']):
                    keys={rp.key(x) for x in z['words']}
                elif l=='en' and w=='black-a-vised':
                    keys={rp.key(x) for x in SCOTS}
                else:continue
                wanted.update(keys);jobs.append((i,w,keys,z))
            if not jobs:continue
            hits,report=full.scan(a.repaired/path,field,N,nheads,pin,wanted);reports[s]=report
            for i,w,keys,z in jobs:
                rr=[r for k in sorted(keys) for r in hits.get(k,[])]
                n=sum(r['count'] for r in rr)
                allobs[i,s]=dict(kind='full_eligible_native_annotation_documented_written_head_envelope',native_rows=rr,source_census=report,native_count=n,denominator=N,
                    source_scope=z,normalized_keys=sorted(keys),native_annotation_not_context_gold=True,
                    zero_only_in_full_eligible_annotation_not_in_underlying_corpus=not n,
                    dictionary='https://www.duden.de/rechtschreibung/similaer' if lang=='de' else ('https://dsl.ac.uk/entry/snd/blackaviced' if lang=='en' else 'archive canonical editorial gloss scope'))
        vals,graphies,verb,lex_report=scan_lexik(a);reports[LEX]=lex_report
        frr,frrep=scan_fr(a,m);reports[FR]=frrep
        for i,s,l,w,lo,hi,pt,st,ev in rows:
            scope=prev.exact_row_scope(db,i,l,w);proof=None;cap=None
            observation=allobs.get((i,s))
            if scope and lo==0 and pt is None and not json.loads(ev).get('conflicts'):
                if observation:
                    # For the document-filtered ruWaC publisher export, absent
                    # native heads cannot certify a zero for the historical corpus.
                    # Positive exact source records remain bounded in native
                    # annotation scope only. English/German are full eligible
                    # annotated inventories as independently checked in D331.
                    if l!='ru' or observation['native_count']>0:
                        cap=prev.cap_count(observation['native_count'],observation['denominator']);proof=observation
                elif s==LEX and w in SIMPLE:
                    ff=SIMPLE[w];ks=[prev.nfc(x) for x in ff]
                    # Blank whole-graphy fields are absent/rare, not missing
                    # grammatical shares (§10.2); all forms must be recorded.
                    if all(len(vals[k])==1 for k in ks):
                        cap=prev.cap_graphies([next(iter(vals[k])) for k in ks])
                        proof=dict(kind='publisher_all_documented_graphies_present_whole_graphy_envelope',recorded_forms=ff,rows=[r for k in ks for r in graphies[k]],publisher_documentation=prev.LEXIK_DOC,graphy_resolution_IPM='0.001',conditional_on_documented_form_inventory=True)
                    else:observation=dict(graphies={k:sorted(vals[k]) for k in ks},missing_recorded_forms=[k for k in ks if not vals[k]])
                elif s==LEX and w=="s'abstenir":
                    # The directly reported phrase frequency is sampled. Bound
                    # the pronominal word by the whole-graphy inventory of the
                    # mandatory conjugated simple verb; use no sample as a cap.
                    ks=sorted(verb);observation=dict(native_verb_graphies=ks,sampled_phrase=lex_report['multimots'])
                    need(all('abst' in rp.key(k) for k in ks),'verb invariant spelling')
                    if len(ks)>=30 and all(len(vals[k])==1 for k in ks) and len(lex_report['multimots'])==1:
                        cap=prev.cap_graphies([next(iter(vals[k])) for k in ks])
                        proof=dict(kind='pronominal_verb_full_graphy_envelope',native_verb_head='abstenir#VERB',native_rows=[r for k in ks for r in graphies[k]],full_graphy_inventory=ks,sampled_phrase_observation_not_used_as_cap=lex_report['multimots'],publisher_documentation=prev.LEXIK_DOC,graphy_resolution_IPM='0.001')
                elif s==FR and w=="s'abstenir":
                    # Upper over every raw publisher annotated head containing
                    # the mandatory verb spelling. The smaller of the two
                    # historical normalization denominators gives the larger
                    # upper; eligibility of excluded heads is not asserted.
                    n=sum(r[2] for r in frr);den=frrep['historical_denominator']
                    if n:
                        cap=prev.cap_count(n,den)
                        proof=dict(kind='native_unfiltered_annotated_component_envelope',native_rows=frr,native_count=n,denominator=den,source_census=frrep,recorded_verb='abstenir',mandatory_normalized_component='abst',historical_denominator_used_for_conservative_upper=True)
            if proof is not None:
                proof.update(scope_identity=scope,source_native_recorded_scope_only=True,actual_lexical_IPM_certified=False,sense_IPM_certified=False,aggregate_upper_only=True,conditional_on_native_annotation_or_documented_written_scope=True)
                patch[i,s]=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],new=[lo,cap,None],state=REV,revision=REV,approved_sha256=m[s]['adapted_sha256'],original_sha256=m[s]['sha256'],proof=proof)
            else:
                req=SOURCES.get(s,dict(reason='multiword_context_or_unmeasured_filtered_head',publisher='locked original source in source-manifest',required='exact source-native contextual or complete typed lexical counts for the documented expression'))
                holds.append(dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],canonical_scope=scope,source_sha256=m[s]['adapted_sha256'],original_sha256=m[s]['sha256'],native_observation=observation,**req))
    need(patch,'no new validated native records')
    need(len(patch)+len(holds)==742,'every residual row accounted for')
    f=a.out/'bounds.jsonl.gz';prev.gz(f,[patch[k] for k in sorted(patch)])
    prev.gz(a.out/'acquisition-ledger.jsonl.gz',holds)
    audit=dict(base_sha256=base,source_manifest_sha256=MAN,correction_sha256=sha(f),corrections=len(patch),sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in patch.values()).items())},reviewed_rows=len(rows),unresolved_rows=len(holds),reasons=dict(C.Counter(x['reason'] for x in holds)),acquisition_ledger_sha256=sha(a.out/'acquisition-ledger.jsonl.gz'),reports=reports,methodology_unchanged=True,source_roster_unchanged=True,global_certified=False,complete=False,production_changed=False)
    ap=a.out/'source-audit.json';prev.write(ap,audit);print('D342_AUDIT',J(audit),flush=True)
    if a.dry_run:return
    def ac(x,m0,mp):need(J(x)==J(audit) and m0==m and sha(mp)==MAN,'audit lock')
    def rc(z,r,cfg,m0,au,db):
        need(J(z)==J(patch[z['lexeme'],z['source']]) and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']),'prior lock')
        need(cfg[z['source']]['sha256']==z['approved_sha256'] and prev.exact_row_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'],'scope and source lock')
    dst=a.out/'D342.sqlite'
    rr=prev.apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=base,ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==len(holds) and rr['corrected_pairs']==len(patch) and rr['source_points']==6673 and rr['legacy_F_recomputed_without_source_changes']==0,'source-only regression')
    with sqlite3.connect(dst.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in db.execute('select language,source_id,count(*) from ipm_lexeme_source where ipm_upper is null group by language,source_id order by language,source_id')]
        need({(i,s) for i,s in db.execute('select lexeme_id,source_id from ipm_lexeme_source where ipm_upper is null')}=={(x['lexeme'],x['source']) for x in holds},'exact acquisition ledger coverage')
    prev.write(a.out/'parent.json',dict(checkpoint='D342',physical_sha256=sha(dst),logical_sha256=rr['logical_delta_sha256'],parent_logical_sha256=parent['logical_sha256'],source_pairs=56650,lexemes=14440,source_interval_updates=len(patch),experimental_unknown_upper=rr['unknown_upper'],previous_experimental_unknown_upper=742,remaining=rem,experimental_only=True,actual_lexical_IPM_recovery_complete=False,methodology_unchanged=True,source_roster_unchanged=True,production_changed=False,global_certified=False,complete=False,integrity_check='ok',foreign_key_check='ok'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','repaired','frraw','forms','unclassified','multimots','documentation','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--dry-run',action='store_true');run(p.parse_args())
