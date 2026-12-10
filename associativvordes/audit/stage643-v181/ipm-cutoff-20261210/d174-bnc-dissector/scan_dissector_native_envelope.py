"""Conservative legacy BNC surface superset for one exact known SEC noun.
The published list filters the native token inventory; count the entire
dissect spelling neighbourhood (including other lexemes and senses).
"""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_CEILING
from hashlib import file_digest
import json
import lzma
from pathlib import Path
import re
import unicodedata

RAW="c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040"
APPROVED="2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f"
DEN=95796123
TARGET="et11:lexeme:10401"
PREFIX=re.compile(r"d[iey]s+e?ct")

def digest(path):
    with open(path,"rb") as f:
        return file_digest(f,"sha256").hexdigest()

def norm(word):
    return "".join(c for c in unicodedata.normalize("NFKD",word.casefold()) if c.isalpha())

def upper(count):
    return str((Decimal(count)*1000000/Decimal(DEN)).quantize(Decimal("0.000001"),rounding=ROUND_CEILING))

def run(raw, approved):
    if (digest(raw),digest(approved)) != (RAW,APPROVED):
        raise ValueError("Source identity mismatch")
    groups=Counter()
    loci=[]
    total=0
    prev=None
    possible=False
    ntypes=0
    with lzma.open(raw,"rb") as f:
        for i,line in enumerate(f,1):
            encoded,n,d=line.split()
            n,d=int(n),int(d)
            total+=n
            if encoded!=prev:
                if prev is not None and encoded<=prev:
                    raise ValueError("Nonmonotonic types")
                ntypes+=1
                word=encoded.decode("utf-8")
                possible=bool(PREFIX.search(norm(word)))
                prev=encoded
            if possible:
                groups[word]+=n
                loci.append([i,word,n,d])
    if (i,ntypes,total)!=(13183627,363828,104778375):
        raise ValueError("Original source rows or total changed")
    if set(groups)==set() or groups["dissector"]!=1:
        raise ValueError("Known positive original head not recovered")
    count=sum(groups.values())
    return dict(schema="stage643-bnc-legacy-native-single-lexeme-surface-envelope/1",
        lexeme=TARGET,membership="et11:membership:10401",sense="et11:sense:10401",
        target_gloss="One who dissects; an anatomist.",
        source="en/bnc-clean2.lemmatized_spacy_ipm6.json",
        approved_sha256=APPROVED,raw_original_sha256=RAW,original_source_records=i,
        original_legacy_denominator_used_by_approved_producer=DEN,
        diagnostic_composition_rule="NFKD casefold keep alphabetic and intersect broad dissect/disect + orthographic neighbourhood; includes compounds, verbs, and all their senses; no narrower semantic allocation",
        wordforms=dict(groups),raw_row_loci=loci,conservative_upper_count=count,
        outward_upper_ipm=upper(count),source_point_or_sense_frequency_established=False,
        not_using_omission_cutoff=True,
        published_head_authority=["https://www.collinsdictionary.com/dictionary/english/dissector",
            "https://i2i.org/wp-content/uploads/2017/11/1864_Longmuir_Walker_Webster.pdf#page=153"],
        coverage_guard="Upper only applies to the exact known English dissector scope under verified archived and dictionary spelling inventory. Distinct derived forms are intentionally counted as extra mass; same-base homonyms need not be disambiguated for this upper. Not a full-source generic zero.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw",type=Path);p.add_argument("approved",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args()
    a.out.write_text(json.dumps(run(a.raw,a.approved),ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
