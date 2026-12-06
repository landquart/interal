"""Proof-based FR/ES transfer for the documented single scientific coinage only."""
from pathlib import Path
import sys
import json
from concurrent.futures import ThreadPoolExecutor

from recover import Batch, C, H, I, source

PINS={
    "fr":("33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c",1852502,4128,"ferritine",
          "366f2a1abd3ef677bf45015ab21d64fecb1a93405e72e3b9ed15b1479470586c"),
    "es":("206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1",954001,4136,"ferritina",
          "26cc323a4c427e7cdb96ed236370c98bac67e12277ee0c8c48f86e67a2a1f5f6"),
}
COMMON={
    "original_1937_fr_title_exact_article_catalogue":"https://ndlsearch.ndl.go.jp/en/books/R100000136-I1570009749546478720",
    "early_primary_naming_report_1942":"https://doi.org/10.1126/science.95.2469.439",
    "1942_visible_reference_and_summary":"https://openalex.org/W2060563924",
    "first_formative_lexicography":"https://www.merriam-webster.com/dictionary/ferritin",
    "independent_exact_old_Ferratin_lexicography":"https://lex.dk/ferratin",
    "exact_latin_adjective":"https://cld.bbaw.de/lemma/lat/ferratus",
    "scientific_1937_name_traced_to_adjective":"https://pmc.ncbi.nlm.nih.gov/articles/PMC4771812/",
}
LOCAL={
    "fr":dict(recipient_name_history="https://theses.univ-orleans.fr/public/2021ORLE3131_va.pdf#page=31",
              separate_apparent_ferrum_segmentation="https://dictionnaire.reverso.net/francais-definition/ferritine",
              exact_technical_recipient="https://www.academie-medecine.fr/le-dictionnaire/index.php?q=ferritine"),
    "es":dict(recipient_lexicographer_Maria_Moliner="https://iedra.es/palabras/ferritina",
              exact_technical_recipient_and_naming="https://www.cun.es/diccionario-medico/terminos/ferritina"),
}
def main(root,fr,es,out):
    b=Batch(root)
    def read(job):
        lang,file=job
        pin,line,ident,w,sha=PINS[lang]
        j,h,t=source(file,{line},pin)[line]
        assert (j["lang_code"],j["word"],j["pos"],h)==(lang,w,"noun",sha)
        return lang,j,h,t
    with ThreadPoolExecutor(2) as pool:
        languages=list(pool.map(read,(("fr",fr),("es",es))))
    witness_rows=[]
    for n in (4115,4119,4143):
        q,=b.c.execute("select m.payload from membership m join binding z on m.id=z.membership_id where m.id=?",(I(n),)).fetchone()
        m=json.loads(q)
        assert m["documented_first_component"]=="-atus:denominal_adjective"
        assert m["documented_model"].endswith(":latin-pivot:ferratus")
        witness_rows.append([I(n),m["documented_model"],H(C(m).encode())])
    for lang,j,h,t in languages:
        pin,line,n,w,_=PINS[lang]
        d=b.archive(n)
        assert j["senses"][0]["glosses"]==[d["gloss"]] and len(j["senses"])==1
        assert not j["senses"][0].get("form_of") and not j["senses"][0].get("alt_of")
        if lang=="fr":
            assert j["etymology_texts"]==["Composé de ferrite et -ine."]
        else:
            assert not j.get("etymology_texts")
        links=COMMON|LOCAL[lang]
        p=dict(lemma=w,source_edition_sha256=pin,original_line=line,raw_sha256=h,trimmed_raw_sha256=t,
              sense_slots={0:j["senses"][0]["glosses"]},source_pos="noun",
              stated_frozen_etymology=j.get("etymology_texts",[]),publisher=links["original_1937_fr_title_exact_article_catalogue"],
              documentary_locators=list(links.values()),primary_sources=links,already_documented_languages=witness_rows,
              reason=("The original 1937 French title already names the exact iron-storage protein. Researchers writing in 1942 report that Laufberger named it in reference to Schmiedeberg's earlier Ferratin while distinguishing the preparations. Merriam-Webster directly describes the historical alteration from that older word and both its etymology and Dansk Fremmedordbog identify ferratus plus -in. For French the Orléans history describes the same adaptation; for Spanish Moliner traces the exact recipient noun to the same early adjectival basis, and the specialist medical entry explicitly recalls the same 1937 naming. The first lexical formative relative to ferr is adjectival -atus, before the protein name. The later ferrite+-ine in a frozen French article and direct ferrum+specialist suffix segmentation also reported in modern explanatory entries are retained as counter-evidence; neither gives an independent dated coinage of this exact protein name. No separate older Ferratin preparation or mineral sense, frequency, A, protected decision or membership was transferred."))
        b.use(n,"ferr:"+lang+":latin-pivot:ferratus","-atus:denominal_adjective",p,witness=4143)
    b.write(out,2)

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
