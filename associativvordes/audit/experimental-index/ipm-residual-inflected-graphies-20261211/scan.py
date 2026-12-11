#!/usr/bin/env python3
"""Read all pinned publisher rows, independent of lemma-ID matching."""
import csv,gzip,hashlib,json,sys,unicodedata
from pathlib import Path
src=Path(sys.argv[1]);out=Path(sys.argv[2])
def norm(s):return unicodedata.normalize("NFC",s).casefold().strip().replace("’","'")
def diag(s):return "".join(c for c in unicodedata.normalize("NFD",norm(s)) if c.isalnum() and not unicodedata.combining(c))
head_forms={
 "transvestite":["transvestite","transvestites"],
 "pulmonologie":["pulmonologie","pulmonologies"],
 "adrénalectomie":["adrénalectomie","adrénalectomies"],
 "plurinationalité":["plurinationalité","plurinationalités","pluri-nationalité","pluri-nationalités"],
 "préterintentionnel":["préterintentionnel","préterintentionnels","préterintentionnelle","préterintentionnelles","préter-intentionnel","préter-intentionnels","préter-intentionnelle","préter-intentionnelles"]
}
pins={
 'lexik_lemmes.tsv.gz':'a4ed2ad413883f1adc116fd99cabc1dc64568deed8e096247dbe749d6e819c23',
 'lexik_formes_mots.tsv.gz':'43df3316f4efb4b4192bbd04e15a2abf647b92839313132ffac470008f1bdf6d',
 'lexik_formes_non_classes.tsv.gz':'b6a7a54039edd15610369cb5e0468c0eddb8b605040d7df93eb217f17824979f',
 'lexik_formes_speciaux.tsv.gz':'b19c7a6550c0c567da1abc486d11dd0f68100727a8a77d62ce498face8ebeab0',
}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
exact={h:set(map(norm,v)) for h,v in head_forms.items()}; diagnostic={h:set(map(diag,v)) for h,v in head_forms.items()}
by_exact={g:h for h,forms in exact.items() for g in forms}
by_diag={g:h for h,forms in diagnostic.items() for g in forms}
results=[]
for name,expected in pins.items():
 p=src/name
 if not p.exists():results.append(dict(file=name,status='not_acquired'));continue
 actual=sha(p)
 if actual!=expected:results.append(dict(file=name,status='identity_mismatch',sha256=actual,expected=expected));continue
 hits=[];n=0
 with gzip.open(p,'rt',encoding='utf-8-sig',newline='') as f:
  rd=csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE)
  for line,r in enumerate(rd,2):
   n+=1
   words={k:r[k] for k in ('lemme','ortho','graphie','forme') if r.get(k)}
   matched={}
   for k,v in words.items():
    h=by_exact.get(norm(v));d=by_diag.get(diag(v))
    if h:matched[h]='exact_surface_or_head'
    elif d and d not in matched:matched[d]='diagnostic_only'
   if matched:
    hits.append(dict(line=line,matched=matched,row={k:r.get(k) for k in ('lemme','ortho','graphie','forme','id_lemme','upos','freq_wikipedia','parts_wikipedia','type') if k in r}))
  fields=rd.fieldnames
 results.append(dict(file=name,status='verified',sha256=actual,rows=n,fields=fields,hits=hits))
out.mkdir(parents=True,exist_ok=True)
report=dict(source='LeXiK v1.0',source_release_pinned=True,head_forms=head_forms,reports=results,new_exact_ipm=0,automatic_integration=False,scope='published graphy/head inventory, not certified full Wikipedia corpus count')
(out/'receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
