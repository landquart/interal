"""Finite two-path analysis of exact Spanish process noun manufactura."""
import gzip
import json
from pathlib import Path
import sys
import audit_es_asimil_compound_history_sensitivity as engine

def run(root,owner,freq,pack):
    engine.LANG="es"
    engine.FAMILY="et11:family:manu"
    engine.ROWS={"et11:membership:82":("manufactura","et11:lexeme:82","et11:sense:82")}
    engine.PATHS={
        "Medieval manu + independent deverbal noun factura":"counterfactual:es:manu:lexical-compound:factura",
        "Earlier Latin manu + participle factus, with later nominalization":"counterfactual:es:manu:lexical-compound:factus",
    }
    out=engine.run(root,owner,freq,pack)
    out["sources"]={
       "spanish_manu_factura":"https://dle.rae.es/manufactura",
       "spanish_review_distinct_factus":"https://lalengua.es/d/barcia/manufactura",
       "old_same_process_meaning_catalan_manu_factura":"https://dcvb.iec.cat/results.asp?word=manufactura",
       "primary_digital_medieval_dictionary_letter_M":"https://svn.code.sf.net/p/ducange/code/!svn/bc/14/xml/M.xml",
       "documented_exact_spanish_1611":"https://www.academia.edu/38983662/_1985_Las_fuentes_documentales_aragonesas_y_el_diccionario_etimol%C3%B3gico_espa%C3%B1ol_de_J_Corominas",
    }
    out["primary_archival_locators"]={
       "letter_M_xml_sha256":"2426bd27092daec8a1d4b3bea95afd0d4255a698ebd8e665fbda90fb285fbeb2",
       "alternate_medieval_spelling":"MANIFACTURA-1, XML line 11253, 1458 Apostolic Chamber archive fol.1181",
       "literal_medieval_process_noun":"MIGNIANUM-1, XML line 38940, 1464 Libri censuales S. Petri construction of doors",
       "related_medieval_verb":"MANIFACTURARE-1, XML line 11259, Genoa statutes book 4, chapter 10, p.108",
    }
    out["claim"]="The exact medieval Latin noun and verb are separately attested. Neither citation reconstructs the first formation before its first surviving use. Earlier Latin participle and independent noun are competing first compound companions, not additional member records. All current results remain hypothetical."
    return out

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    out.write_bytes(gzip.compress((json.dumps(run(root,owner,freq,pack),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
