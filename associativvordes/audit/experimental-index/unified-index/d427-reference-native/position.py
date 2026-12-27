"""Methodology pp. 18–21, 41. This module covers explicitly encoded IPA segments only.
A word IPA alone is not a homologous position. Caller supplies reviewed word/slot locators.
"""
from fractions import Fraction as F
import json,sqlite3,sys,collections
V={}
for chars,h in [('iyɨʉɯu',100),('ɪʏʊ',85),('eøɘɵɤo',72),('əɛœɜɞʌɔ',50),('æɐ',25),('aɶɑɒ',0)]:
 for ch in chars:
  back=0 if ch in 'iyɪʏeøɛœæaɶ' else 50 if ch in 'ɨʉɘɵəɜɞɐ' else 100
  V[ch]=(h,back,int(ch in 'yʉuʏʊøɵoœɞɔɶɒ'))
C={}
for chars,place in [('pbmɸβ',10),('fvɱʋ',15),('θð',25),('tdnszlɹrɾ',30),('ʈɖɳʂʐɽɭɻ',38),('ʃʒt͡ʃd͡ʒ',45),('cɟɲçʝjʎ',55),('kɡgŋxɣɰʟ',70),('qɢɴχʁʀ',85),('ħʕ',95),('ʔhɦ',100)]:
 units=['ʃ','ʒ','t͡ʃ','d͡ʒ'] if place==45 else list(chars)
 for ch in units:
  ma=10 if ch in 'pbtdʈɖcɟkgɡqɢʔ' else 15 if len(ch)>1 else 20 if ch in 'ɸβfvθðszʂʐʃʒçʝxɣχʁħʕhɦ' else 30 if ch in 'mɱnɳɲŋɴ' else 45 if ch in 'lɭʎʟ' else 42 if ch in 'rɾɽʀɹɻ' else 40
  C[ch]=(place,ma,int(ch not in ['p','t','ʈ','c','k','q','ʔ','ɸ','f','θ','s','ʂ','ʃ','ç','x','χ','ħ','h','t͡ʃ']),int(ch in 'mɱnɳɲŋɴ'),int(ch in 'lɭʎʟ'),int(ch in 'ʈɖɳʂʐɽɭɻ'),int(ch in 'rɾɽʀɹɻʁ'))
def features(s):
 mods=set(s)&set('ːˑʲʷʰ̃˞');base=''.join(v for v in s if v not in mods)
 length=F(1) if 'ː' in mods else F(1,2) if 'ˑ' in mods else F(0)
 if base in V:
  if mods&set('ʲʷʰ'):raise ValueError('unsupported vowel modifier')
  h,b,r=V[base];return 'V',[F(h,100),F(b,100),int('̃' in mods),r,int('˞' in mods),length]
 if base in C:
  if mods&set('̃˞'):raise ValueError('unsupported consonant modifier')
  p,m,voice,n,l,re,ro=C[base];return 'C',[F(m-10,35),F(p-10,90),n,voice,l,int('ʰ' in mods),re,ro,length,int('ʷ' in mods),int('ʲ' in mods)]
 raise ValueError('unsupported segment: '+s)
def dist(a,b):
 x,u=features(a);y,v=features(b)
 if x!=y:return F(1)
 weights=[3200,2900,1200,1400,700,600] if x=='V' else [1164,2328,1067,1261,776,873,388,679,679,485,300]
 return sum(F(k,10000)*abs(i-j) for k,i,j in zip(weights,u,v))
def closest(s,opts):
 vals={a:dist(s,a) for a in opts};return tuple(a for a,z in vals.items() if z==min(vals.values()))
def query(d,opts,inputs,groups,proto=None):
 # positions with shared lemma variants must have been verified against the actual linked article.
 # Owner decision, 2026-12-26: split one lemma's mean IPM equally across distinct attested pronunciations;
 # then split each pronunciation's share equally across its equidistant closest candidate sounds.
 if len(set(opts))<2 or len(opts)!=len(set(opts)):raise ValueError('distinct candidate sounds required')
 rates=collections.defaultdict(lambda:collections.defaultdict(F));att=collections.defaultdict(set);seen=set()
 for r in inputs:
  l,w=r['lang'],r['word'];key=(l,w)
  if key in seen:raise ValueError('repeat lemma, merge source pronunciations first')
  seen.add(key);treat={}
  for line,idx,start,end,seg in r['reviewed_segments']:
   hit=d.execute('select ipa from pronunciation_observation where lang=? and word=? and line=? and idx=?',(l,w,line,idx)).fetchone()
   if not hit or not (0<=start<end<=len(hit[0])) or hit[0][start:end]!=seg:raise ValueError('does not match linked source IPA')
   choices=closest(seg,opts)
   ipa=hit[0]
   if ipa in treat and treat[ipa]!=choices:raise ValueError('conflicting reviewed positions for identical pronunciation')
   treat[ipa]=choices;att[l].update(choices)
  if not treat:raise ValueError('need reviewed homologous position')
  vals=[F(str(v)) for v, in d.execute('select ipm from indexed_lemma_rate where lang=? and word=?',(l,w))]
  if not vals or not sum(vals):continue
  mean=sum(vals)/len(vals)
  for ch in treat.values():
   for o in ch:rates[l][o]+=mean/len(treat)/len(ch)
 shares={l:{o:a/sum(v.values()) for o,a in v.items()} for l,v in rates.items() if sum(v.values())}
 sums={o:sum((s.get(o,0) for s in shares.values()),F()) for o in opts};best=[o for o in opts if sums[o]==max(sums.values())]
 group_counts={o:len({groups[l] for l,a in att.items() if o in a}) for o in best}
 if len(best)>1:best=[o for o in best if group_counts[o]==max(group_counts.values())]
 if len(best)>1 and proto in best:best=[proto]
 return {'result':best,'shares':{l:{o:float(v) for o,v in s.items()} for l,s in shares.items()},'sums':{o:float(v) for o,v in sums.items()},'group_counts_for_frequency_tie':group_counts,'audited_input_only':True}
if __name__=='__main__':
 d=sqlite3.connect(sys.argv[1]);r=json.load(open(sys.argv[2]));print(json.dumps(query(d,r['candidate_sounds'],r['inputs'],r['language_groups'],r.get('documented_prototype_sound')),ensure_ascii=False))
