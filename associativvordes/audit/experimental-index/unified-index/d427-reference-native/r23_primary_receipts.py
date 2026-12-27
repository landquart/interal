"""Publish original decisions and aggregate/sample address hashes only. Source text stays in the owner's corpus."""
import collections,hashlib,json,math,sys,zipfile,csv,io,pathlib
from r22_final_emc_floor import H,sha
Z=1.96;DN=50335501;WEX={3,4,12,14,16,17,18,19,22,27,29,30,39,41,44,49,50,55,57}
ATOM={1,3,5,6,11,12,13,16,17,19,21,22,24,25,28,36,40,43,50,54,57,58,59,60,61,62,63}
UEX={11,23,28,39,48,59,81,85,91,95,101,109,127,150,151,176,236}
SOURCE='https://github.com/landquart/interal/blob/d14dbcca2504f78929bc6170bd92a44d0656c2c5/corpora/english-mixed/frequency/code/clean_stage2.py'
def interval(k,n):
 p=k/n;cent=(p+Z**2/(2*n))/(1+Z**2/n);half=Z*math.sqrt(p*(1-p)/n+Z**2/(4*n*n))/(1+Z**2/n);return max(0,cent-half),min(1,cent+half)
def seal(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def build(outfile):
 assert sha(H/'r22-en-clean_stage2.py')=='e2ab426679edf4044cd07366979ad77dd975e3f97f16cd1019571698d486fcf5'
 src=H/'Interal_EN_Mixed_1.0.jsonl.zst';assert sha(src)=='c989d1ad9c5689260e18006d422cb602a432804ca36b52d91d54e9d504f2350a'
 z=zipfile.ZipFile(H/'Interal_EN_Mixed_English_Frequencies.zip');bm=z.read('qa/stage2-clean-manifest.json');m=json.loads(bm);assert hashlib.sha256(bm).hexdigest()=='e5a21a0c561dfda450068c3ab7ab371979c1b27779c861dc08f602db5e1b57a4'
 m0=json.load(open(H/'r22-final-frame.PRIVATE.json'));a=json.load(open(H/'r23-full-frame.PRIVATE.json'));raw=json.load(open(H/'r22-pile-contexts.PRIVATE.json'));loss=m['primary_not_reselected_documents_by_genre']
 z3=zipfile.ZipFile(H/'Interal_EN_Mixed_English_Frequencies_R3_EXPERIMENTAL.zip');posraw=z3.read('accepted-lemma-pos.tsv');pos={r['lemma']:r for r in csv.DictReader(io.StringIO(posraw.decode()),delimiter='\t') if r['upos']=='NOUN' and r['lemma'] in ('urine','autumn','atom','pile','pilus','pore','aliment','adverb')}
 assert all(abs(int(v['count'])*1e6/DN-float(v['ipm']))<1e-5 for v in pos.values())
 facts={'autumn':('autumnus','15236859-n','autumn%1:28:00::','https://www.oxfordlearnersdictionaries.com/us/definition/english/autumn','season between summer and winter; not an event name, attributive label or a metaphor','autumn- retained; neutral loss of source declension ending; noun only for the season itself'),'atom':('atomus','14619225-n','atom%1:27:00::','PWN30:14619225-n / methodology p28','physical constituent of a chemical element; excludes proper names, software tokens, data-format labels and figurative tiny pieces','atom- retained; no additional lexical derivational affix; methodology expressly requires noun only'),'urine':('ūrīna','14855724-n','urine%1:27:00::','https://www.oxfordlearnersdictionaries.com/definition/english/urine','excreted liquid; also transparent noun modifiers naming the fluid (e.g. sample of urine); uncertain uses not counted','urine < French < Latin urina; preserves ur-in structure and no added lexical affix. Nominal substance only; action of urinating is not the substance')}
 out={}
 for w in ('autumn','atom','urine'):
  donor,scope,sk,lex,note,form=facts[w]
  if w=='autumn':
   v=m0[w];M=v['M'];assert M==325;sample=v['sample'];n=len(sample);yes=sorted(set(range(n))-WEX);k=len(yes);addresses=[r[1:4] for r in sample];B=v['max_loss'];lo=interval(k,n)[0];floor=(M*lo-B)/DN*1e6;method='p28_Wilson_95_one_token_per_unchanged_document_then_subtract_worst_removed_docs';details={'frame_by_genre':v['genre_counts']}
  else:
   frame=a[w];M=len(frame);n=64 if w=='atom' else M;sample=frame[:n];yes=sorted(ATOM if w=='atom' else set(range(n))-UEX);k=len(yes);addresses=[r[1:4] for r in sample];g=collections.defaultdict(collections.Counter)
   for i,(_,l,identity,s,t) in enumerate(frame):
    if w=='atom' or i in yes:g[l][identity]+=1
   loss_per={l:sum(n0 for _,n0 in bydoc.most_common(loss.get(l,0))) for l,bydoc in g.items()};B=sum(loss_per.values())
   if w=='atom':
    assert M==942;lo=interval(k,n)[0];floor=(M*lo-B)/DN*1e6;method='p28_Wilson_95_over_fixed_token_frame_cap8_per_doc_minus_worst_possible_removed_tokens';details={'max_token_loss_by_genre':loss_per}
   else:
    assert M==243;floor=(k-B)/DN*1e6;method='all_243_stratum_tokens_reviewed_no_statistical_extrapolation_then_worst_loss_from_confirmed_tokens';details={'max_confirmed_token_loss_by_genre':loss_per}
  assert floor>=3 and floor<=float(pos[w]['ipm']) and len(set(tuple(x) for x in addresses))==n
  out[w]=dict(language='en',lemma=w,pos='noun',donor=donor,target=scope,sense_key=sk,source_lexicon=lex,morphological_and_pos_review=form,scope_review=note,source='EMC',source_list_noun_pos_count=int(pos[w]['count']),source_list_noun_ipm=float(pos[w]['ipm']),denominator=DN,frame_size=M,inspected=n,confirmed=k,confirmed_indices=yes,whole_address_frame_hash=seal([r[1:4] for r in a[w]]) if w!='autumn' else None,sample_address_hash=seal(addresses),max_deletion_cost=B,lower_ipm=floor,threshold_ipm=3,method=method,**details)
 # The same-source Stage1 upper limit must not be copied to final EMC.
 v=raw['pile'];assert v['M']==889 and len(v['samples'])==64;lo,hi=interval(3,64); upper=hi*889*1e6/50000000
 diag={'word':'pile','scope':'hair_covering','source_version':'EMC Stage1 ONLY (before 561 reserve documents were selected)','source_words':50000000,'surface_occurrences_including_other_POS_and_senses':889,'sample_n':64,'clear_target':0,'conservatively_possible_indices':[18,21,38],'sample_address_hash':seal([r[1:4] for r in v['samples']]),'conservative_upper_ipm':upper,'final_EMC_noun_observation_ipm':float(pos['pile']['ipm']),'final_primary_verdict':'not_transferred_from_Stage1; final upper would require covering additions','English_pilus_final_noun_ipm':float(pos['pilus']['ipm'])}
 res={'positive_preselection_by_meaning_not_source_popularity':out,'pile_stage1_only':diag,'not_admitted_from_lexical_upper_bounds':{w:{'count':v['count'],'noun_ipm':v['ipm'],'decision':'below_3_in_this_named_source_only'} for w,v in pos.items() if float(v['ipm'])<3},'source_pins':{'stage1_archive_sha256':sha(src),'stage2_manifest_sha256':hashlib.sha256(bm).hexdigest(),'r3_POS_table_sha256':hashlib.sha256(posraw).hexdigest(),'stage2_cleaner_sha256':sha(H/'r22-en-clean_stage2.py'),'stage2_cleaner_path':SOURCE},'interpretation':'Country/sense-specific frequency results only; no new family type and no A/Pe. For the R20 family already present, the EN primary can now be registered inside it. Other two are positive receipts attached to the candidate review for later admission, not invented families.'}
 pathlib.Path(outfile).write_text(json.dumps(res,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print({w:(v['inspected'],v['confirmed'],v['max_deletion_cost'],v['lower_ipm']) for w,v in out.items()},'pile_Stage1_upper',upper)
if __name__=='__main__':build(sys.argv[1])
