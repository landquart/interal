#!/usr/bin/env python3
"""Experimental ordinary German lexical projection. No corpus text, deployment, or upload."""
import argparse,collections,gzip,hashlib,json,math,os,pathlib,re,sys,tempfile,unicodedata as U
import xml.etree.ElementTree as ET
import zstandard as Z

POS=frozenset('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON SCONJ VERB'.split())
MORPH={'A':'ADJ','J':'ADJ','ADJ':'ADJ','N':'NOUN','NOUN':'NOUN','V':'VERB','VERB':'VERB','ADV':'ADV',
 'PRO':'PRON','PRON':'PRON','PREP':'ADP','NUM':'NUM','DET':'DET','INTJ':'INTJ','CONJ':'CCONJ'}
ON={'n':'NOUN','v':'VERB','a':'ADJ','s':'ADJ','r':'ADV'}
WN={'noun':'NOUN','verb':'VERB','adj':'ADJ','adv':'ADV','prep':'ADP','postp':'ADP','pron':'PRON',
 'det':'DET','intj':'INTJ','num':'NUM','part':'PART','particle':'PART','article':'DET'}
CLOSED=frozenset('ADP AUX CCONJ DET INTJ NUM PART PRON SCONJ'.split())
FORM_OR_ERROR=frozenset({'form-of','misspelling','error-misspelling','reconstruction'})
PROPER_POS=frozenset({'name','proper-noun','proper noun'})
PROPER_SENSE=frozenset({'proper-noun','given-name','surname','family-name','place-name'})
JOIN=re.compile("[-‐‑'’]")
ID=re.compile(r'^(?:[^@\s]+@[^@\s]+|(?:(?:https?|ftp)://|www\.)\S+|[#@][\w.-]+)$',re.I)
GOLD_MASK={'gsd':8,'hdt':16,'pud':32}
WD,ONET,MNET=1,2,4
PINNED={
 'odenet-v1.4.xml':(27406059,'f0924734b829389f312171b831d1c5278e544a87e9df860763c16593e2c93b17'),
 'gsd-r219-train.conllu':(19637803,'6cb1b600029292fb7bf60531a1d6d7824544791d732c0f7abae8102a2ac337bf'),
 'gsd-r219-dev.conllu':(904919,'01e8e674973592747ffe9a8c77fcf9d2f5936a8484e731ad4f76254318a8952c'),
 'gsd-r219-test.conllu':(1206749,'595070aa50b706a91dc66f17c296f7a9a25cbc75269f177c27680fb1c21528ab'),
 'hdt-r219-test.conllu':(24939130,'ebfc12668fdd968cc470169443216417364b1111abf6a79f2ba36df5a9976ada'),
 'pud-r219-test.conllu':(1718019,'ddb5869a9ea750fffcc1f8f4ce1fbddc4ab51d5c200443b7be066b984db43338'),
 'kaikki-enwiktionary-de-20261001.jsonl.gz':(99294210,'e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520'),
 'MorphyNet-deu.inflectional.v1':(23258436,'a5715136406aa37e2b8aa7e1ad4e5f228bc4d9885fd0abe4f29950c4aa020c86'),
 'MorphyNet-deu.derivational.v1':(1057628,'21a5fb2432e14fd995cc3ce1b44fef0f975c25c2e8368232df006395cf97033c')}

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def jc(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()

def exact(s):return U.normalize('NFC',s)

def form(s):
 if not s or len(s)>160 or ID.fullmatch(s) or exact(s)!=s:return 'identifier_or_invalid_scalar'
 atoms=JOIN.split(s)
 if any(not x or any(U.category(c)[0] not in 'LMN' for c in x) for x in atoms):return 'outside_single_lexical_form'
 if not any(c.isalpha() for c in s):return 'raw_numeral_or_nonword'
 if any(U.category(c)[0]=='N' for c in s):return 'mixed_alphanumeric_needs_ordinary_witness'
 return 'letters'

def ipm(n,N):
 q,r=divmod(n*10**12,N);q+=2*r>N or (2*r==N and q%2)
 return f'{q//10**6}.{q%10**6:06d}'

def pin(p):
 e=PINNED[p.name]
 if (p.stat().st_size,sha(p))!=e:raise ValueError(f'not the released reference version: {p.name}')
 return p

class Evidence:
 def __init__(self):
  self.types=collections.defaultdict(int);self.proper=set();self.ud_surface=set()
  self.ud_n=collections.Counter();self.known_conj=set();self.totals=collections.Counter()
 def add(self,l,p,mask):
  l=exact(l)
  if p in POS and form(l) in {'letters','mixed_alphanumeric_needs_ordinary_witness'}:
   self.types[l,p]|=mask
   self.totals[mask]+=1
 def decision(self,l,p):
  if p in {'PROPN','X'}:return 'outside_protected_or_unresolved_POS'
  if p not in POS:raise ValueError('unexpected source UPOS')
  k=(l,p); f=form(l)
  if f not in {'letters','mixed_alphanumeric_needs_ordinary_witness'}:return f
  e=self.types.get(k,0); lexical=e&7; ud=e&56; strong=e&WD
  agree=ud.bit_count()>=2
  if f!='letters' and not (strong and (lexical.bit_count()>=2 or (ud and k in self.ud_surface))):
   return 'held_alphanumeric_without_converging_ordinary_attestation'
  if l in self.proper and not ((strong and (lexical.bit_count()>=2 or agree)) or (lexical.bit_count()>=2 and agree)):
   closed_double_attestation=(f=='letters' and l==l.lower() and p in CLOSED and agree and k in self.ud_surface and self.ud_n[k]>=10)
   if not closed_double_attestation:return 'held_public_proper_homography_without_corroborated_common_use'
   return 'retain_UD_closed_class_exact_repeat_despite_external_proper_homograph'
  if strong:return 'retain_wiktionary_ordinary_exact'
  if lexical:return 'retain_other_public_lexicon_exact'
  if agree and (p in CLOSED or k in self.ud_surface):return 'retain_multiple_UD_ordinary_exact'
  if p in CLOSED and ud and k in self.ud_surface and self.ud_n[k]>=4:return 'retain_UD_closed_class_exact_repeat'
  return 'held_no_independently_reviewable_ordinary_lemma_POS'

def read_ud(e,path):
 fam=path.name.split('-',1)[0];mask=GOLD_MASK[fam];s=set()
 with path.open(encoding='utf-8') as f:
  for line in f:
   u=line.rstrip('\r\n')
   if not u:
    e.ud_n.update(s);s.clear();continue
   if u.startswith('#'):continue
   r=u.split('\t'); assert len(r)==10
   i,form0,l,p,x,features,_,rel,_,misc=r
   if not i.isdigit() or l=='_' or 'Foreign=Yes' in features or 'Typo=Yes' in features:continue
   l=exact(l)
   if p=='PROPN' or rel=='flat:name':e.proper.add(l);continue
   if p not in POS:continue
   e.add(l,p,mask);s.add((l,p))
   if exact(form0)==l:e.ud_surface.add((l,p))
  e.ud_n.update(s)

def read_wiki(e,path):
 with gzip.open(path,'rt',encoding='utf-8') as gz:
  for line in gz:
   x=json.loads(line);l=x.get('word');p=x.get('pos','');
   if x.get('lang_code')!='de' or not isinstance(l,str) or not l:continue
   l=exact(l)
   if p in PROPER_POS:
    e.proper.add(l);continue
   if p not in WN and p!='conj':continue
   scope=x.get('senses',[])
   if any(set(z.get('tags',[]))&PROPER_SENSE for z in scope):e.proper.add(l)
   if not any(not (set(s.get('tags',[]))&(FORM_OR_ERROR|PROPER_SENSE)) and not s.get('form_of') and not s.get('proper_noun') for s in scope):continue
   if p=='conj':
    e.known_conj.add(l)
    for pp in ('CCONJ','SCONJ'):
     if e.types.get((l,pp),0)&56:e.add(l,pp,WD)
   else:e.add(l,WN[p],WD)

def read_odenet(e,path):
 syns=set();entries=[]
 p=ET.iterparse(path,events=('start','end')); head=next(p)[1]
 for event,node in p:
  if event!='end':continue
  tag=node.tag.rsplit('}',1)[-1]
  if tag=='LexicalEntry':
   ls=[z for z in node if z.tag.rsplit('}',1)[-1]=='Lemma']; sense=[z.get('synset') for z in node if z.tag.rsplit('}',1)[-1]=='Sense']
   if len(ls)==1 and sense:
    q=ls[0];l=q.get('writtenForm');pos=ON.get(q.get('partOfSpeech',''))
    if l and pos:entries.append((l,pos,sense))
   node.clear()
  elif tag=='Synset':
   if any(x.get('relType')=='instance_hypernym' for x in node):syns.add(node.get('id'))
   node.clear()
  elif tag=='Lexicon':head.clear()
 for l,p,s in entries:
  if all(x in syns for x in s):e.proper.add(exact(l))
  else:e.add(l,p,ONET)

def read_morph(e,fp,dp):
 with fp.open(encoding='utf-8') as f:
  for line in f:
   l,_,p,*_=line.rstrip('\r\n').split('\t');t=MORPH.get(re.split(r'[;| .]',p)[0])
   if t:e.add(l,t,MNET)
 with dp.open(encoding='utf-8') as f:
  for line in f:
   a,b,j,k,*_=line.rstrip('\r\n').split('\t')
   for l,p in ((a,j),(b,k)):
    if p in MORPH:e.add(l,MORPH[p],MNET)

def prepared(source,dictionary):
 e=Evidence()
 for name in sorted(PINNED):
  if name.endswith('.conllu'):read_ud(e,pin(source/name))
 read_odenet(e,pin(source/'odenet-v1.4.xml'))
 read_morph(e,pin(dictionary/'MorphyNet-deu.inflectional.v1'),pin(dictionary/'MorphyNet-deu.derivational.v1'))
 read_wiki(e,pin(source/'kaikki-enwiktionary-de-20261001.jsonl.gz'))
 return e

def inspect(e,source,receipt,dest=None,verify_corrected_lineage=None):
 r=json.loads(receipt.read_bytes());h=sha(source); N=r['observed_N'];assert type(N) is int and N>0 and h==r['artifact_sha256']
 if dest is not None:
  assert r['complete_R7_mechanically'] and r['ready_blocks']==478 and r['observed_documents']==540094 and r['observed_preliminary_words']==44118198
  assert r['integer_Decimal_IPM_equal_and_verified_after_decompress']
  if verify_corrected_lineage is None: assert r['all_S5_vs_independent_S4_exact_scoped_counts_equal']
  else: verify_corrected_lineage(r,h)
 t=collections.Counter();w=collections.Counter();hap=collections.Counter();pcount=collections.Counter();total=0;prev=None;result=[]; vocab=set()
 with Z.open(source,'rt',encoding='utf-8') as z:
  hdr=json.loads(next(z));assert hdr[0]=='header' and hdr[1]['observed_N']==N and hdr[1]['schema'].startswith('interal-de-observed-frequency-v1')
  for line in z:
   q=json.loads(line)
   if q[0]!='global':continue
   _,l,p,n,v=q; k=(l,p);assert type(n) is int and 0<n<=N and v==ipm(n,N) and (prev is None or prev<k)
   prev=k;total+=n;d=e.decision(l,p);t[d]+=1;w[d]+=n;hap[d]+=n==1
   if d.startswith('retain_'):
    pcount[p]+=n;result.append((l,p,n,v));vocab.add(l)
 assert total==N and result and sum(w.values())==N
 out={'scope_exact_mechanically_complete':r['complete_R7_mechanically'],'scope_blocks':r['ready_blocks'],'denominator_input_unchanged':N,
      'public_candidate_pair_rows':len(result),'public_candidate_distinct_lemmas':len(vocab),'candidate_positive_occurrences':sum(pcount.values()),
      'retained_one_occurrence_pairs':sum(n==1 for _,_,n,_ in result),'exact_count_not_reestimated':True,'no_minimum_corpus_frequency':True,
      'no_casefold_or_eszett_merger':True,'route_pair_counts':dict(t),'route_occurrences':dict(w),'route_singletons':dict(hap),
      'retained_mass_per_UPOS':dict(pcount),'references_exact_distinct_pairs':len(e.types),
      'public_lexical_identity_checks_not_contextual_model_accuracy':True,'private_full_counts_unchanged':True,'nothing_uploaded':True,
      'withheld_is_not_zero':True,'use_only_in_separate_experimental_branch_not_for_legacy_index_consumer':True}
 out['retained_closed_class_rows']=sum(p in CLOSED for _,p,_,_ in result)
 if dest is not None:
  assert dest.parent.is_dir() and not dest.exists() and dest.name=='german_mixed.experimental.lemma_pos_ipm6.jsonl.zst'
  x=['header',{'schema':'interal-de-reviewed-global-alphabetic-v1','denominator':N,'columns':['lemma','UPOS','count','IPM'],
              'release_kind':'noncommercial experimental ordinary lexical projection','count_policy':'source categories never exposed; retained positive rows preserve exact original counts',
              'admission':'not registered for the associative index','order':'NFC case sensitive then UPOS','missed':'missing does not mean zero'}]
  with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as f:
   temp=pathlib.Path(f.name)
   try:
    with Z.ZstdCompressor(level=7,write_checksum=True,threads=0).stream_writer(f,closefd=False) as c:
     c.write(jc(x))
     for v in result:c.write(jc(v))
    f.flush();os.fsync(f.fileno())
    assert temp.stat().st_size<90*1024**2
    with Z.open(temp,'rt',encoding='utf-8') as f2:
     assert json.loads(next(f2))==x
     for y,z in zip(f2,result,strict=True):assert tuple(json.loads(y))==z
    os.link(temp,dest);out['experimental_public_candidate_sha256']=sha(dest);out['bytes']=dest.stat().st_size
   finally:temp.unlink(missing_ok=True)
 return out

def fixture():
 e=Evidence();e.add('Maße','NOUN',WD);e.add('Masse','NOUN',WD);e.add('auch','ADV',8);e.add('auch','ADV',16);e.ud_surface.add(('auch','ADV'))
 e.add('zu','PART',8);e.add('zu','PART',16);e.add('Alice','NOUN',ONET);e.proper.add('Alice');e.add('3D-Druck','NOUN',WD)
 e.add('3D-Druck','NOUN',ONET);e.add('Müller','NOUN',WD);e.add('Müller','NOUN',MNET);e.proper.add('Müller')
 e.add('sein','AUX',8);e.add('sein','AUX',16);e.proper.add('sein');e.ud_surface.add(('sein','AUX'));e.ud_n['sein','AUX']=20
 assert e.decision('Maße','NOUN')==e.decision('Masse','NOUN')=='retain_wiktionary_ordinary_exact'
 assert e.decision('Muller','NOUN')=='held_no_independently_reviewable_ordinary_lemma_POS'
 assert e.decision('Müller','NOUN').startswith('retain_') and e.decision('Müller','PROPN').startswith('outside_')
 assert e.decision('Alice','NOUN').startswith('held_public_proper_') and e.decision('Alice','PROPN').startswith('outside_')
 assert e.decision('3D-Druck','NOUN').startswith('retain_') and e.decision('A384B','NOUN').startswith('held_alphanumeric_')
 assert e.decision('zu','PART').startswith('retain_') and e.decision('auch','ADV').startswith('retain_')
 assert e.decision('sein','AUX')=='retain_UD_closed_class_exact_repeat_despite_external_proper_homograph'
 for l in ('hallo@example.com','@matz','https://example.com','1.14.25.0','AB\u200bde','geheime Redewendung'):
  assert not e.decision(l,'NOUN').startswith('retain_')
 assert ipm(1,3)=='333333.333333' and ipm(2,3)=='666666.666667'
 print('Projection fixtures: exact case/ß, POS/function words, corroborated common-vs-name, attested lexical alphanumeric vs identifiers, exact IPM/N, ties unrestricted.')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reference-dir',type=pathlib.Path);p.add_argument('--morphynet',type=pathlib.Path)
 p.add_argument('--archive',type=pathlib.Path);p.add_argument('--receipt',type=pathlib.Path);p.add_argument('--selftest',action='store_true')
 p.add_argument('--experimental-output-local-only',type=pathlib.Path);a=p.parse_args()
 if a.selftest:fixture();return
 assert all((a.reference_dir,a.morphynet,a.archive,a.receipt))
 e=prepared(a.reference_dir,a.morphynet); y=inspect(e,a.archive,a.receipt,a.experimental_output_local_only)
 print(jc(y).decode(),end='')
if __name__=='__main__':main()
