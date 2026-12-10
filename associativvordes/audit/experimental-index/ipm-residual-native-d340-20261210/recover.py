#!/usr/bin/env python3
"""D340: independent remaining-source observations and documented lemma envelopes.
No substituted corpora, source weights, sense points, or membership changes."""
import argparse,collections as C,csv,decimal,gzip,hashlib,io,json,lzma,sqlite3,sys,tarfile,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply
sys.path.insert(0,str(H.parent/'ipm-recovery-d182-wikiforms'))
import replay as rp
D=decimal.Decimal;Q=D('.000001')
BASE='ccb7fe306d77592d4ed9455d810c8b1b9dc84eccc0c7a07c254f734460b5f64e'
MAN='4c68acc9656a41fb7ef569f5229bf8ba9b877d030074dd01939d4ea895c57c76'
PARENT='4872a2571c00002a4d60dbec74f21b87fd211b2226164dad15238ae8dbe2d376'
OBS='b076cdccf98e00a74562804a3defac9611bb976466f77bb114b4e966c45c3348'
RES='afd2ba98f6b0e8b3f73f2305cc81706428efe245814ff176de23aac26803d958'
HIST='724647440c0fc0c4d8b45b39c68b47746c3e9255bd4eb6ee6f6d41b8cc4674e4'
FORMS='43df3316f4efb4b4192bbd04e15a2abf647b92839313132ffac470008f1bdf6d'
DOC='f8bb6bc1768218fa53afc9b4271258f8a53ba9577030bf239e0dcc56f4fdc359'
REV='d340-documented-native-graphy-and-inflection-envelope'
LEDGER='stage643_ipm_residual_native_d340'
LEXIK=rp.LEXIK; LEXIQUE=rp.LEXIQUE; RNC=rp.RNC;COR=rp.COR;LIF=rp.LIF;SLR=rp.SLR
LEXIK_DOC='https://lexique.lectura.world/documentation#10-les-frequences'
# Dictionary witnesses establish the actual recorded forms; they are not frequency sources.
ES={
'pedicoj':(['pedicoj','pedicojes'],['https://dle.rae.es/pedicoj','https://es.wiktionary.org/wiki/pedicoj']),
'presciencia':(['presciencia','presciencias'],['https://dle.rae.es/presciencia']),
'autopiloto':(['autopiloto','autopilotos'],['https://dle.rae.es/autopiloto']),
'logograma':(['logograma','logogramas'],['https://dle.rae.es/logograma']),
'fonólogo':(['fonólogo','fonóloga','fonólogos','fonólogas'],['https://dle.rae.es/fon%C3%B3logo']),
'maternalismo':(['maternalismo','maternalismos'],['https://www.fbbva.es/diccionario/?lema=maternalismo']),
'pulmonología':(['pulmonología','pulmonologías'],['https://temporalraeweb.rae.es/dhle/pulmonolog%C3%ADa']),
'transvestismo':(['transvestismo','transvestismos','travestismo','travestismos'],['https://www.tremedica.org/wp-content/uploads/n35-tradyterm-MartinArias.pdf']),
}
PLURAL={'vacances':'https://www.larousse.fr/dictionnaires/francais/vacance/80851','mémoires':'https://www.larousse.fr/dictionnaires/francais/m%C3%A9moire/50402'}
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gz(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as f:
        for x in rows:f.write((J(x)+'\n').encode())
def loadgz(p,pin):
    need(sha(p)==pin,'locked earlier evidence '+str(p))
    with gzip.open(p,'rt',encoding='utf8') as f:return [json.loads(x) for x in f]
def nfc(w):return unicodedata.normalize('NFC',w).casefold()
def cap_count(n,den):return float((D(n)*1000000/D(den)).quantize(Q,rounding=decimal.ROUND_CEILING))
def cap_graphies(vs):
    # The publisher counts whole graphies on the full corpus (§10.2);
    # absent rare graphies have no count. Unlike a missing analysis share
    # (§10.3), the blank whole-graphy count is not an unmeasured POS share.
    # Retain a resolution unit even for blank graphies, not an exact zero.
    return float(sum((D(v or '0')+D('.001') for v in vs),D(0)).quantize(Q,rounding=decimal.ROUND_CEILING))
def exact_row_scope(db,i,l,w):
    # Source-level spelling envelope only. Do not repair or merge identities.
    q=db.execute('SELECT language,word FROM ipm_lexeme WHERE id=?',(i,)).fetchone()
    if q!=(l,w):return None
    scopes=list(db.execute('SELECT kind,id FROM ipm_scope WHERE lexeme_id=? ORDER BY kind,id',(i,)))
    if not scopes:return None
    mem=list(db.execute('SELECT id,language,payload FROM membership WHERE lexeme_id=? ORDER BY id',(i,)))
    if any(ll!=l or json.loads(p).get('word')!=w or json.loads(p).get('lexeme')!=i for _,ll,p in mem):return None
    return dict(lexeme=i,language=l,recorded_word=w,scope_rows=[list(x) for x in scopes],
                membership_sha256=[[j,hashlib.sha256(p.encode()).hexdigest()] for j,_,p in mem],
                prior_proper_scope=rp.proper_scope(db,i,l,w),scope='recorded lexical head and dictionary-attested forms only')
def source_audit_fr_rnc(a,manifest,rows):
    wanted=C.defaultdict(set)
    for x in rows:
        if x['source'] in (RNC,LEXIQUE):
            z=x['scope']
            if z:wanted[x['source']].update(z['words'])
    out={};matches={}
    for s in (RNC,LEXIQUE):
        raw=rp.raw_member(a.artifacts,manifest[s]);want=wanted[s]
        targets=C.defaultdict(set)
        for w in want:
            k=nfc(w).replace('ё','е') if s==RNC else nfc(w).replace('œ','oe').replace('æ','ae')
            targets[k].add(w)
        found=C.defaultdict(list);n=0;mass=0
        if s==RNC:
            for j,line in enumerate(lzma.decompress(raw).decode('utf8').splitlines(),1):
                r=line.split('\t');n+=1;mass+=int(r[1]);w,sep,pos=r[0].rpartition('_')
                if sep:
                    for q in targets.get(nfc(w).replace('ё','е'),()):
                        found[q].append([j,w,pos,int(r[1]),int(r[2]),int(r[4])])
            need((n,mass)==(55425,66577252),'RNC original rows and mass')
            scope='document-filtered raw export; absence does not bound corpus IPM'
        else:
            for j,r in enumerate(csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),delimiter='\t'),2):
                n+=1
                for field in ('lemme','ortho'):
                    for q in targets.get(nfc(r[field]).replace('œ','oe').replace('æ','ae'),()):
                        found[q].append([j,field,r['lemme'],r['ortho'],r['cgram'],r['freqlemlivres'],r['freqlivres']])
            scope='filtered lexical inventory; absent lemma not corpus absence'
        out[s]=dict(source_sha256=manifest[s]['sha256'],rows=n,raw_mass=mass if s==RNC else None,
                    checked_recorded_words=len(want),matched_words=len(found),scope=scope)
        matches[s]=found
    return out,matches
def frantext_probe(a,manifest):
    # The Lexique author points to the Frantext table for raw frequencies
    # (2019 forum post); its README describes 31.39m items, not the 14.8m
    # Lexique3 denominator. Test exact surface dominance, never substitute.
    if not a.frantext.is_file():return dict(available=False,identity_verified=False)
    p=a.frantext
    try:
        with p.open(encoding='utf-8-sig') as f:
            first=f.readline().rstrip('\r\n').split('\t')
            # Detect columns by data type; the known file format has word/count/IPM.
            data=[first]+[x.rstrip('\r\n').split('\t') for x in f]
        entries={};bad=0;mass=0
        for line in data:
            if len(line)<2:bad+=1;continue
            try:n=int(line[1].replace(' ',''))
            except ValueError:bad+=1;continue
            k=nfc(line[0]);entries[k]=entries.get(k,0)+n;mass+=n
        raw=rp.raw_member(a.artifacts,manifest[LEXIQUE]);freq=C.defaultdict(list)
        for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),delimiter='\t'):
            v=D(r['freqlivres'].replace(',','.'))
            if v>0:freq[nfc(r['ortho'])].append(v)
        # Compare maximum single typed surface frequency, not summed
        # duplicated homograph rows. A superset must at least dominate it.
        misses=[];violations=0;common=0
        for w,vs in freq.items():
            n=entries.get(w,0);v=max(vs);minimum=max(D(0),(v-D('.01'))*D('14.8'))
            common+=w in entries
            if D(n)<minimum:
                violations+=1
                if len(misses)<20:misses.append(dict(word=w,frantext_count=n,lexique_minimum_count=str(minimum)))
        return dict(available=True,sha256=sha(p),rows=len(data),parsed_keys=len(entries),mass=mass,unparsed_rows=bad,
                    lexique_positive_graphies=len(freq),common_graphies=common,necessary_dominance_violations=violations,
                    examples=misses,identity_verified=False,source_replacement_authorized=False,
                    source='https://www.lexique.org/databases/Frantext/Frantext.tsv',
                    documentation='https://openlexicon.fr/datasets-info/Frantext/README-Frantext.html',
                    author_statement='https://groups.google.com/g/lexiqueorg/c/C2fJ6JLQPK8/m/xN5I4eVFBAAJ')
    except (UnicodeError,ValueError,KeyError) as e:
        return dict(available=True,sha256=sha(p),identity_verified=False,error=repr(e))
def run(a):
    parent=json.loads(a.parent.read_text());manifest=json.loads(a.manifest.read_text())
    need(parent['checkpoint']=='D339' and parent['logical_sha256']==PARENT and sha(a.base)==parent['physical_sha256']==BASE and sha(a.manifest)==MAN,'exact D339 input')
    need(sha(a.forms)==FORMS and sha(a.documentation)==DOC,'exact LeXiK release')
    a.out.mkdir(parents=True,exist_ok=False)
    old=loadgz(a.residual,RES);history=loadgz(a.history,HIST);observed=loadgz(a.lexik_observations,OBS)
    by_old={(x['lexeme'],x['source']):x for x in old};by_hist={(x['lexeme'],x['source']):x for x in history}
    by_lexik={(x['lexeme'],x['source']):x for x in observed}
    patch={};diagnostics=[];reports={}
    with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        pending=list(db.execute('select lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence from ipm_lexeme_source where ipm_upper is null order by source_id,lexeme_id'))
        need(len(pending)==793 and len({(r[0],r[1]) for r in pending})==793,'exact residual census')
        need(all((i,s) in by_old and (i,s) in by_hist for i,s,*_ in pending),'prior residual keys')
        need(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'input integrity')
        jobs=[dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],scope=rp.proper_scope(db,i,l,w)) for i,s,l,w,lo,hi,pt,st,ev in pending]
        reports['source_native_recheck'],native=source_audit_fr_rnc(a,manifest,jobs)
        reports['frantext_identity_probe']=frantext_probe(a,manifest)
        # Whole-graphy census for explicitly plural-only heads.
        forms=C.defaultdict(list);nf=0
        with gzip.open(a.forms,'rt',encoding='utf-8-sig',newline='') as f:
            for j,r in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
                nf+=1
                if nfc(r['ortho']) in PLURAL:
                    forms[nfc(r['ortho'])].append(dict(line=j,graphy=r['ortho'],lemma=r['lemme'],head_id=r['id_lemme'],upos=r['upos'],graphy_IPM=r['freq_wikipedia']))
        need(nf==2349919,'LeXiK full form census')
        # Spanish native inventories: exact documented singular/plural and
        # gender forms; broader accent-folded bucket used for upper only.
        wanted={rp.key(x) for ff,_ in ES.values() for x in ff}
        raw=rp.raw_member(a.artifacts,manifest[COR]);heads,parents,frows,invalid,info=rp.corpes(raw,wanted);reports[COR]=info
        raw=rp.raw_member(a.artifacts,manifest[LIF]);lif,info=rp.lifcach(raw,wanted);reports[LIF]=info
        surface={}
        for s in [SLR]+[s for s in manifest if s.startswith('es/hermit_')]:
            raw=rp.raw_member(a.artifacts,manifest[s]);rows=[];mass=0;nrows=0
            if s==SLR:
                with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
                    data=json.load(t.extractfile('es_wordlist.json'))
                iterator=data.items()
            else:
                iterator=(line.strip().rsplit(maxsplit=1) for line in raw.decode('utf8').splitlines() if line.strip())
            for j,(w,n) in enumerate(iterator,1):
                n=int(n);nrows+=1;mass+=n
                if rp.key(w).startswith('pedicoj'):rows.append([j,w,n])
            surface[s]=rows
            reports[s]=dict(raw_rows=nrows,raw_mass=mass,denominator=manifest[s]['normalization_denominator'],source_sha256=manifest[s]['sha256'])
        for i,s,l,w,lo,hi,pt,st,ev in pending:
            oldrow=by_old[i,s];hr=by_hist[i,s];scope=exact_row_scope(db,i,l,w)
            record=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],prior_reason=oldrow['hold_reason'],
                        prior_rescan_state=hr['old_rescan_state'],source_sha256=manifest[s]['adapted_sha256'],
                        original_sha256=manifest[s]['sha256'],scope=scope)
            if s in native:
                sc=oldrow['scope'];record['native_recheck_rows']=[r for k in (sc['words'] if sc else []) for r in native[s].get(k,[])]
            proof=None;cap=None
            if lo!=0 or pt is not None or json.loads(ev).get('conflicts') or scope is None:
                reason='prior_evidence_or_identity_conflict'
            elif s==LEXIK:
                z=by_lexik[i,s];record['previous_native_state']=z['state']
                if z['state']=='unmeasured_graphy_retained_unknown' and z['scope']==scope['prior_proper_scope'] and z['heads'] and z['graphy_IPM'] and not z['unclassified'] and all(len(v)==1 for v in z['graphy_IPM'].values()):
                    vs=[v[0] for v in z['graphy_IPM'].values()];need(any(not v for v in vs),'expected blank whole graphy')
                    cap=cap_graphies(vs);proof=dict(kind='publisher_full_corpus_graphy_resolution_envelope',prior_native_observation=z,blank_whole_graphies=sum(not v for v in vs),
                        graphy_resolution_IPM='0.001',publisher_documentation=LEXIK_DOC,documentation_sha256=DOC,
                        distinction='whole-corpus graphy count (§10.2), not unobserved sample analysis share (§10.3)',
                        blank_graphies_interpreted_as_unobserved_rare_graphies_with_one_resolution_unit_upper=True,
                        conditional_on_publisher_documented_count_inventory=True)
                    reason='documented_graphy_envelope'
                elif w in PLURAL and forms.get(w) and scope['prior_proper_scope'] and scope['prior_proper_scope']['words']==[w]:
                    # Use all observed casefolded graphies, not a masculine/
                    # feminine homograph's lemma total.
                    fs=C.defaultdict(set)
                    for r in forms[w]:fs[r['graphy']].add(r['graphy_IPM'])
                    if all(len(v)==1 and next(iter(v)) for v in fs.values()):
                        cap=cap_graphies([next(iter(v)) for v in fs.values()])
                        proof=dict(kind='plural_only_dictionary_head_whole_graphy_envelope',dictionary=PLURAL[w],publisher_documentation=LEXIK_DOC,
                            native_rows=forms[w],graphy_resolution_IPM='0.001',no_singular_count_transfer=True)
                        reason='plural_graphy_envelope'
                    else:reason='plural_graphy_frequency_incomplete'
                else:reason='publisher_head_or_full_graphy_scope_missing'
            elif l=='es' and w in ES and s in (COR,LIF):
                ff,urls=ES[w];keys={rp.key(x) for x in ff}
                sc=scope['prior_proper_scope']
                if sc and (sc['editorial_label'] or any(p!='noun' for p in sc['positions']) or not set(sc['words'])<=set(ff)):
                    reason='dictionary_POS_or_alias_scope_conflict'
                else:
                    if s==COR:
                        ids=set().union(*(parents.get(k,set()) for k in keys))
                        if ids&invalid:reason='native_parent_sum_conflict';rs=None
                        else:rs=[heads[j] for j in sorted(ids)];n=sum(r[4] for r in rs);den=184108153
                    else:
                        rs=sorted({r[0]:r for k in keys for r in lif.get(k,[])}.values());n=sum(r[3] for r in rs);den=451339902
                    if rs is not None:
                        cap=cap_count(n,den);proof=dict(kind='complete_published_native_annotated_recorded_form_envelope',dictionary_urls=urls,
                            recorded_forms=ff,matching_rows=rs,native_count=n,denominator=den,
                            full_native_inventory_census=reports[s],annotation_not_context_gold=True)
                        reason='native_dictionary_head_envelope'
            elif l=='es' and w=='pedicoj' and s in surface:
                rs=surface[s];den=manifest[s]['normalization_denominator'];n=sum(r[2] for r in rs)
                cap=cap_count(n,den);proof=dict(kind='locked_full_surface_prefix_envelope',dictionary_urls=ES[w][1],recorded_forms=ES[w][0],
                    broad_normalized_prefix='pedicoj',native_rows=rs,native_count=n,denominator=den,
                    allocation_independent=True,source_surface_inventory_not_original_context=True)
                reason='pedicoj_surface_envelope'
            elif s==RNC:reason='document_filtered_source_full_unfiltered_counts_unavailable'
            elif s==LEXIQUE:reason='filtered_lexical_inventory_no_proven_same_corpus_raw_count'
            else:reason='unresolved_source_scope_or_missing_native_count'
            if proof is not None:
                proof.update(scope_identity=scope,source_native_recorded_scope_only=True,actual_lexical_IPM_certified=False,sense_IPM_certified=False,
                             not_true_corpus_token_or_sense_certification=True,aggregate_upper_only=True)
                patch[i,s]=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],
                    new=[lo,cap,None],state=REV,revision=REV,approved_sha256=manifest[s]['adapted_sha256'],original_sha256=manifest[s]['sha256'],proof=proof)
                record['new_interval']=[lo,cap]
            record['decision']=reason;record['source_slot_changed']=proof is not None
            diagnostics.append(record)
    need(patch,'no new source corrections')
    need(len(diagnostics)==793,'all remaining rows independently dispositioned')
    f=a.out/'bounds.jsonl.gz';gz(f,[patch[k] for k in sorted(patch)])
    gz(a.out/'all-residual-review.jsonl.gz',diagnostics)
    sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in patch.values()).items())}
    audit=dict(base_sha256=BASE,source_manifest_sha256=MAN,correction_sha256=sha(f),corrections=len(patch),sources=sources,
        reviewed_rows=len(diagnostics),decision_census=dict(C.Counter(z['decision'] for z in diagnostics)),reports=reports,
        review_sha256=sha(a.out/'all-residual-review.jsonl.gz'),methodology_unchanged=True,source_roster_unchanged=True,
        global_certified=False,complete=False,production_changed=False)
    ap=a.out/'source-audit.json';write(ap,audit);print('D340_AUDIT',J(audit),flush=True)
    if a.dry_run:return
    def ac(x,m,mp):need(x==audit and m==manifest and sha(mp)==MAN,'audit lock')
    def rc(z,r,cfg,m,au,db):
        need(z==patch[z['lexeme'],z['source']] and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']),'prior row')
        need(cfg[z['source']]['sha256']==z['approved_sha256'] and exact_row_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'],'scope and source lock')
    dst=a.out/'D340.sqlite'
    rr=apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=BASE,ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==793-len(patch) and rr['corrected_pairs']==len(patch) and rr['source_points']==6673 and rr['legacy_F_recomputed_without_source_changes']==0,'source-only regression')
    with sqlite3.connect(dst.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in db.execute('select language,source_id,count(*) from ipm_lexeme_source where ipm_upper is null group by language,source_id order by language,source_id')]
    need(sum(z['unknown'] for z in rem)==rr['unknown_upper'],'residual census')
    write(a.out/'parent.json',dict(checkpoint='D340',physical_sha256=sha(dst),logical_sha256=rr['logical_delta_sha256'],parent_logical_sha256=PARENT,
        source_pairs=56650,lexemes=14440,source_interval_updates=len(patch),experimental_unknown_upper=rr['unknown_upper'],
        previous_experimental_unknown_upper=793,remaining=rem,experimental_only=True,actual_lexical_IPM_recovery_complete=False,
        methodology_unchanged=True,source_roster_unchanged=True,production_changed=False,global_certified=False,complete=False,integrity_check='ok',foreign_key_check='ok'))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('base','parent','manifest','artifacts','residual','history','lexik-observations','forms','documentation','frantext','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--dry-run',action='store_true');run(p.parse_args())
