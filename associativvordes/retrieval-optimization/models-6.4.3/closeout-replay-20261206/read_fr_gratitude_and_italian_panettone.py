"""Read-only comparison of exact root-relative documentary hypotheses."""
from pathlib import Path
import gzip,json,sys
import audit_es_asimil_compound_history_sensitivity as e
root,owner,freq,pack,out=map(Path,sys.argv[1:])
def audit(key,family,lang,scope,word,scenarios,refs,note):
    e.ROWS={f'et11:membership:{scope}':(word,f'et11:lexeme:{scope}',f'et11:sense:{scope}' if key=='gratitude' else None)}
    e.PATHS=scenarios; e.FAMILY='et11:family:'+family; e.LANG=lang
    r=e.run(root,owner,freq,pack)
    assert r['identity'][0]['sense']==f'et11:sense:{scope}'
    r['historical_primary_references']=refs;r['claim']=note
    return key,r
x=dict((
    audit('gratitude','grat','fr',5204,'gratitude',
          {'explicit medieval Latin positive gratitudo via -itudo':'counterfactual:fr:grat:latin-pivot:gratitudo','French backformation from earlier ingratitude':'stage643:model:grat:fr:prefix:negative:in'},
          {'Latin original historical positive q106 a1 and q107 a2':'https://www.corpusthomisticum.org/sth3106.html','TLFi negative chronology and donor':'https://www.cnrtl.fr/etymologie/ingratitude','Academie positive etymology':'https://www.dictionnaire-academie.fr/article/A9G1303','Littre Latin-positive etymology':'https://www.littre.org/definition/gratitude'},
          'The medieval Latin positive is explicitly attested in the Leonine text of Aquinas, not inferred from juxtaposed spellings. This addresses medieval availability, not whether the French noun was directly borrowed or backformed from the earlier attested French negative. No Latin classical attestation or unique French transmission is claimed.'),
    audit('panettone','pan','it',13060,'panettone',
          {'Direct Milanese augmentative of pan before standard Italian borrowing':'counterfactual:it:pan:milanese-augmentative:-aton','Standard Italian analysis using the diminutive panetto first':'counterfactual:it:pan:native-diminutive:-etto'},
          {'Historical specialist corpus verifies Milanese direct augmentative and actual 1606-1899 denominations':'https://vocabolario.atliteg.org/lemmario/panettone/10725','Roma Sapienza Canazza archival study of two spellings in the same author':'https://iris.uniroma1.it/retrieve/60233682-2487-4d14-8ac2-807cb8ecabee/TesidottoratoCanazza%20DEF.pdf#page=131','Italian national dictionary':'https://www.treccani.it/vocabolario/panettone/','Recipient etymological archive containing the competing standard Italian derivation':'https://temporalraeweb.rae.es/dhle/panet%C3%B3n'},
          'The linguistic corpus and original historical data support the inherited Milanese augmentative. Written alternation in Collodi also weakens a sole modern derivation, but cannot independently disprove later standard Italian reanalysis or re-formation. Models remain conditional, no French transfer.')
))
out.write_bytes(gzip.compress((json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode(),mtime=0))
