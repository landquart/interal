"""Split distinct French observed candidate roles without treating taxonomy as normative inclusion."""
from argparse import ArgumentParser
from pathlib import Path
from lxml import html
from decimal import Decimal
from collections import defaultdict
import csv,json
from inventory_model_frequency_scopes import digest,dump
from recover_corpus_pos_strata import read_fr,PINS
from verify_french_securus_outside_book_wiki_bounds import BOOKPIN
from replay_raw_ipm_sources import broad

D={
 'constricteur':("450c317cf0812cac84435cd564bde6418f0937df258a71371e18575834d8e5db","fr-constricteur-adj.html","https://www.cnrtl.fr/definition/constricteur/adjectif",("Muscle constricteur","Dér. du rad. de constrictus","subst. masc.")),
 'constrictif':("8a7782e8e7001e3b69a41bf9b6161874a1ce7fed24b82f2a23e824d8e06b8dfc","fr-constrictif.html","https://www.dictionnaire-academie.fr/article/A9_0083",("adjectif","Emprunté du latin constrictivus")),
 'constrictor':("3ebdf6e14ec010126aae5f97a8b56c919b5e391323852ad78746041c2d6e7f9a","fr-constrictor.html","https://www.dictionnaire-academie.fr/article/A9C3773",("adjectif","Employé seulement dans l’expression Boa constrictor")),
 'vasoconstricteur':("9eecd70f17ce142eb5bef07f218b4df90cd343ca4c516c4a39727672a5834b57","fr-vasoconstricteur.html","https://www.dictionnaire-academie.fr/article/A9V0228",("adjectif","Composé de vaso","constricteur")),
}
def run(w,book,wiki,ed):
    if (digest(book),digest(wiki))!=(BOOKPIN,PINS["fr"]):raise ValueError("source bytes changed")
    bk=defaultdict(list);wp=defaultdict(list);forms=defaultdict(list)
    keys={broad(w0):w0 for w0 in D}
    with book.open(encoding="utf-8-sig",newline="") as f:
        t=csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE)
        for r in t:
            if broad(r["lemme"]) in keys:
                key=keys[broad(r["lemme"])]
                forms[key].append([t.line_num,r["lemme"],r["ortho"],r["cgram"],r["islem"],r["freqlemlivres"],r["freqlivres"]])
                if r["lemme"] in D and r["islem"]=="1":
                    bk[key].append([t.line_num,r["ortho"],r["cgram"],r["freqlemlivres"]])
    for i,k,word,p,n in read_fr(wiki,set(D)):
        wp[word].append([i,k,p,str(n)])
    rows=[]
    for w0,(pin,f,url,marks) in D.items():
        p=ed/f
        if digest(p)!=pin:raise ValueError("editor edition changed")
        text=" ".join(html.fromstring(p.read_bytes()).text_content().split())
        if not all(m in text for m in marks):raise ValueError(("exact publisher did not document scope",f))
        condition=(
            "taxonomic_expression_only_confirmed_in_publisher; not blanket normative exclusion" if w0=="constrictor"
            else "original publisher documents both precise adjective and substantive uses; frequency envelopes stay separate" if w0=="constricteur"
            else "historical source morphology independently witnessed; there may be distinct recipient POS scopes")
        rows.append(dict(word=w0,original_editor=[url,pin],scoped_editorial_observation=condition,
            book_literal_rows_not_assigned_to_a_sense=bk[w0],wiki_literal_rows_not_assigned_to_a_sense=wp[w0],
            book_publisher_enumerated_forms=forms[w0],
            no_book_lemma_head_has_been_synthesized_from_an_inflected_row=not bk[w0] and bool(forms[w0]),
            publisher_printed_zeros_only_not_absence_or_sourcewide_coverage=bool(forms[w0]) and all(Decimal(a[5])==0 and Decimal(a[6])==0 for a in forms[w0]),
            archive_membership_unchanged=True,no_lexeme_frequency_inferred_by_this_note=True,production_changed=False))
    n="stage643-french-constringere-publisher-role-census"
    p=dict(observed_exact_external_heads=len(rows),lexical_isolation_or_normative_exclusion_not_inferred=True,
        production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),rows))
    (w/(n+"-receipt.json")).write_text(json.dumps(p,indent=2,sort_keys=True)+"\n");print(p)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","book","wiki","editors"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.book,a.wiki,a.editors)
