#!/usr/bin/env python3
"""D344: recover lexical-head notation and multiword component envelopes;
compare the same publisher's previous French edition and audit every hold.
No missing data imputation, corpus substitution or production change."""
import argparse,collections as C,csv,decimal,gzip,hashlib,importlib.util,io,json,lzma,sqlite3,sys,unicodedata
from pathlib import Path
H=Path(__file__).resolve().parent
def module(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
prev=module('d340',H.parent/'ipm-residual-native-d340-20261210/recover.py')
rp=prev.rp;D=prev.D;J=prev.J;need=prev.need;sha=prev.sha
BASE='d5eac3abd806b2e25d374d0125fde4644d54432119bf1f7ec506919689f986c3'
PARENT='ca1a3a93c6a74ce19dce63595ba866455f87b413281029213361490bb0048c79'
MAN=prev.MAN
LEDGER='stage643_ipm_final_head_notation_d344'
REV='d344-documented-head-notation-and-raw-component'
LX=rp.LEXIQUE;LK=rp.LEXIK;RNC=rp.RNC;RW=rp.RW
EN='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
OLD_LEDGER='950149238587dd971afaa7fbd160666eeb0133fb6a5f078c0c00fcad038f7ee1'
def nfc(w):return unicodedata.normalize('NFC',w).casefold().replace('’',"'")
def key(w):return rp.key(w.replace('œ','oe').replace('æ','ae'))
def old_new_lexique(a,manifest,rows):
    raw=rp.raw_member(a.artifacts,manifest[LX])
    current=C.Counter();past=C.Counter();found=C.defaultdict(list);oldfound=C.defaultdict(list)
    targets=C.defaultdict(set)
    for i,s,l,w,*_ in rows:
        if s==LX:targets[key(w)].add(w)
    targets[key('abstenir')].add("s'abstenir")
    def record(data,bag,out):
        n=0
        for line,r in enumerate(csv.DictReader(io.StringIO(data.decode('utf-8-sig')),delimiter='\t',quoting=csv.QUOTE_NONE),2):
            n+=1
            tup=(r['ortho'],r['lemme'],r['cgram'],str(D(r['freqlivres'].replace(',','.'))),str(D(r['freqlemlivres'].replace(',','.'))))
            bag[tup]+=1
            wanted=set().union(*(targets.get(key(x),set()) for x in tup[:2]))
            for w in wanted:out[w].append([line,*tup])
        return n
    n=record(raw,current,found)
    need(n==142694,'Lexique383 census')
    old=gzip.decompress(a.lexique382.read_bytes())
    # Publisher notes state 3.83 only minor phonological corrections; compare
    # every typed word and both book-frequency fields, without assuming parity.
    m=record(old,past,oldfound)
    diff1=current-past;diff2=past-current
    report=dict(current_sha256=manifest[LX]['sha256'],previous_gzip_sha256=sha(a.lexique382),previous_body_sha256=hashlib.sha256(old).hexdigest(),
        current_rows=n,previous_rows=m,common_frequency_rows=sum((current&past).values()),current_only_rows=sum(diff1.values()),previous_only_rows=sum(diff2.values()),frequency_vector_identical=current==past,
        previous_only_examples=[list(x)+[v] for x,v in sorted(diff2.items())[:30]],current_only_examples=[list(x)+[v] for x,v in sorted(diff1.items())[:30]],
        previous_edition_url='https://www.lexique.org/databases/Lexique382/Lexique382.tsv.gz',publisher_release_notes='https://www.lexique.org/databases/Lexique383/RELEASE%20NOTES-Lexique.txt',previous_edition_not_used_as_replacement=True)
    return found,oldfound,report
def raw_uk(a,manifest):
    sys.path.insert(0,str(H.parent/'ipm-source-repair/wacky-denominators-20261210'))
    from rebuild import member_bytes
    need(sha(a.uk)==manifest[EN]['sha256'],'original UK native archive')
    h=hashlib.sha256();tail=b'';mass=rows=0;hits=[]
    for ch in member_bytes(a.uk):
        h.update(ch);lines=(tail+ch).split(b'\n');tail=lines.pop()
        for line in lines:
            c,w=line.rstrip(b'\r').split(b'\t',1);n=int(c);rows+=1;mass+=n
            # The documented plural is alter egos. The mandatory written
            # ego component survives as a noun head or joined expression.
            if b'ego' in w.lower() or b'e.g.o' in w.lower():
                hits.append([rows,w.decode('latin1'),n])
    need(not tail.strip() and (rows,mass,h.hexdigest())==(10938989,2128165157,'fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb'),'original UK full corpus annotation census')
    den=manifest[EN]['normalization_denominator']
    need(den==1793710860,'approved corrected denominator')
    return hits,dict(rows=rows,raw_export_mass=mass,body_sha256=h.hexdigest(),original_sha256=sha(a.uk),normalization_denominator=den,
                     full_unfiltered_annotated_head_inventory=True)
def russian(a,m,rows):
    jobs=C.defaultdict(set);reports={};obs={}
    for i,s,l,w,*_ in rows:
        if s not in (RNC,RW):continue
        if w=='альтер эго':jobs[s].add('эго')
        else:
            label=w.split(' (')[0]
            jobs[s].add(key(label))
    for s in (RNC,RW):
        raw=rp.raw_member(a.artifacts,m[s]);data=lzma.decompress(raw).decode('utf8');nr=mass=0;hits=C.defaultdict(list);doc=C.Counter()
        for line,r in enumerate(data.splitlines(),1):
            t=r.split('\t');n=int(t[1]);nr+=1;mass+=n;doc[int(t[4])]+=1
            word,sep,pos=t[0].rpartition('_')
            if sep:
                k=key(word)
                if k in jobs[s] or 'эго' in k and 'эго' in jobs[s]:
                    hits[k].append([line,word,pos,n,int(t[2]),int(t[4])])
        expected=(55425,66577252) if s==RNC else (493246,1581955656)
        need((nr,mass)==expected,'source mass/census '+s)
        reports[s]=dict(rows=nr,mass=mass,minimum_published_document_count=min(doc),document_count_distribution_lowest=sorted(doc.items())[:12],
            source_sha256=m[s]['sha256'],publisher_filter='https://ssharoff.github.io/frqc/#org1',document_filtered_absence_not_zero=True)
        for i,ss,l,w,*_ in rows:
            if ss!=s:continue
            k=key(w.split(' (')[0])
            obs[i,s]=[r for k0,rr in hits.items() if k0==k or w=='альтер эго' and 'эго' in k0 for r in rr]
    return obs,reports
def main(a):
    parent=json.loads(a.parent.read_text());m=json.loads(a.manifest.read_text())
    need(parent['checkpoint']=='D342' and sha(a.base)==BASE==parent['physical_sha256'] and parent['logical_sha256']==PARENT and sha(a.manifest)==MAN,'exact D342 checkpoint')
    before=prev.loadgz(a.ledger,OLD_LEDGER);old={(r['lexeme'],r['source']):r for r in before}
    need(len(old)==len(before)==738,'prior acquisition ledger')
    a.out.mkdir(parents=True,exist_ok=False)
    patch={};holds=[];reports={}
    with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        rows=list(db.execute('select lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence from ipm_lexeme_source where ipm_upper is null order by source_id,lexeme_id'))
        need({(r[0],r[1]) for r in rows}==old.keys(),'exact residual identity')
        need(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'base integrity')
        found,oldfound,reports[LX]=old_new_lexique(a,m,rows)
        en,reports[EN]=raw_uk(a,m)
        ru,rs=russian(a,m,rows);reports.update(rs)
        for i,s,l,w,lo,hi,pt,st,ev in rows:
            z=old[i,s];scope=prev.exact_row_scope(db,i,l,w);proof=None;cap=None
            if s==LX:
                z['d344_native_rows']=found.get(w,[])
                z['d344_previous_edition_rows']=oldfound.get(w,[])
            if (i,s) in ru:z['d344_native_rows']=ru[i,s]
            if scope and lo==0 and pt is None and not json.loads(ev).get('conflicts'):
                if s==LX and w=="s'abstenir":
                    rr=[r for r in found[w] if nfc(r[2]) in ('abstenir',"s'abstenir") and r[3]=='VER']
                    # Source lemma counts have one repeated value per typed
                    # head. Deduplicate repeated inflections, not different heads.
                    vals=C.defaultdict(set)
                    for r in rr:vals[nfc(r[2])].add(D(r[5]))
                    if vals and all(len(v)==1 for v in vals.values()):
                        cap=float(sum((next(iter(v))+D('.01') for v in vals.values()),D(0)))
                        proof=dict(kind='publisher_pronominal_head_notation_upper',native_rows=rr,source_lemma_frequencies={k:str(next(iter(v))) for k,v in sorted(vals.items())},dictionary='https://www.dictionnaire-academie.fr/article/QDL069',dictionary_head='https://www.dictionnaire-academie.fr/article/A9A0178',publisher_frequency_definition='https://openlexicon.fr/datasets-info/Lexique382/Manuel_Lexique3.html',essentially_pronominal_verb=True,aggregate_source_head_only=True,not_sense_or_context_gold=True)
                elif s==EN and w=='alter ego':
                    # Use all occurrences of potentially relevant raw annotation
                    # labels, including noneligible labels. Never assign the
                    # component's IPM as a point to the multiword expression.
                    n=sum(r[2] for r in en);den=reports[EN]['normalization_denominator']
                    need(n>0,'positive raw component inventory')
                    cap=prev.cap_count(n,den)
                    proof=dict(kind='unfiltered_native_annotated_mandatory_component_upper',native_rows=en,native_count=n,denominator=den,source_census=reports[EN],dictionary='https://dictionary.cambridge.org/dictionary/english/alter-ego',recorded_forms=['alter ego','alter egos'],mandatory_component='ego',unrelated_labels_deliberately_included=True)
            if proof is not None:
                proof.update(scope_identity=scope,source_native_recorded_scope_only=True,actual_lexical_IPM_certified=False,sense_IPM_certified=False,aggregate_upper_only=True,conditional_on_native_lexical_annotation=True)
                patch[i,s]=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],new=[lo,cap,None],state=REV,revision=REV,approved_sha256=m[s]['adapted_sha256'],original_sha256=m[s]['sha256'],proof=proof)
            else:holds.append(z)
    need(len(patch)+len(holds)==738 and patch,'residual accounting')
    f=a.out/'bounds.jsonl.gz';prev.gz(f,[patch[k] for k in sorted(patch)])
    prev.gz(a.out/'acquisition-ledger.jsonl.gz',holds)
    audit=dict(base_sha256=BASE,source_manifest_sha256=MAN,correction_sha256=sha(f),corrections=len(patch),sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in patch.values()).items())},reviewed_rows=len(rows),unresolved_rows=len(holds),reasons=dict(C.Counter(x['reason'] for x in holds)),acquisition_ledger_sha256=sha(a.out/'acquisition-ledger.jsonl.gz'),reports=reports,methodology_unchanged=True,source_roster_unchanged=True,global_certified=False,complete=False,production_changed=False)
    ap=a.out/'source-audit.json';prev.write(ap,audit);print('D344_AUDIT',J(audit),flush=True)
    if a.dry_run:return
    def ac(x,m0,mp):need(J(x)==J(audit) and m0==m and sha(mp)==MAN,'audit lock')
    def rc(z,r,cfg,m0,au,db):
        need(J(z)==J(patch[z['lexeme'],z['source']]) and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']),'prior lock')
        need(cfg[z['source']]['sha256']==z['approved_sha256'] and prev.exact_row_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'],'scope and source lock')
    dst=a.out/'D344.sqlite'
    rr=prev.apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=BASE,ledger=LEDGER,revision=REV,audit=ac,row=rc))
    need(rr['unknown_upper']==len(holds) and rr['corrected_pairs']==len(patch) and rr['source_points']==6673 and rr['legacy_F_recomputed_without_source_changes']==0,'source-only regression')
    with sqlite3.connect(dst.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        rem=[dict(language=l,source=s,unknown=n) for l,s,n in db.execute('select language,source_id,count(*) from ipm_lexeme_source where ipm_upper is null group by language,source_id order by language,source_id')]
        need({(i,s) for i,s in db.execute('select lexeme_id,source_id from ipm_lexeme_source where ipm_upper is null')}=={(x['lexeme'],x['source']) for x in holds},'exact acquisition ledger coverage')
    prev.write(a.out/'parent.json',dict(checkpoint='D344',physical_sha256=sha(dst),logical_sha256=rr['logical_delta_sha256'],parent_logical_sha256=PARENT,source_pairs=56650,lexemes=14440,source_interval_updates=len(patch),experimental_unknown_upper=rr['unknown_upper'],previous_experimental_unknown_upper=738,remaining=rem,experimental_only=True,actual_lexical_IPM_recovery_complete=False,methodology_unchanged=True,source_roster_unchanged=True,production_changed=False,global_certified=False,complete=False,integrity_check='ok',foreign_key_check='ok'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','ledger','artifacts','lexique382','uk','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--dry-run',action='store_true');main(p.parse_args())
