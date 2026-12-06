"""Non-committing sensitivities of the two preserved history disputes."""
from pathlib import Path
import gzip, json, sys
import audit_es_asimil_compound_history_sensitivity as engine

CASES=(
 ('es','dent',3566,'dentadura','Conjunto de dientes que para morder',
  {'Prior independent dentado formation, then -ura':'counterfactual:es:dent:latin-pivot:dentatus',
   'Direct collective suffix -adura on the diente base':'counterfactual:es:dent:native-collective:-adura'},
  {'exact_dentition_subsenses':'https://dle.rae.es/dentadura',
   'historical_explicit_dentado_route':'https://lalengua.es/d/calandrelli/dentadura',
   'prior_dentado':'https://dle.rae.es/dentado',
   'original_historical_chronology':'https://bibliamedieval.es/bibliateca.es/corominas/DATA/HTML/diente.html'}),
 ('it','hered',5313,'ereditare',None,
  {'Prior independent Latin hereditas then hereditare':'stage643:model:hered:it:latin-pivot:hereditas',
   'Direct learned verb on heres without an independently used earlier noun formative':'counterfactual:it:hered:latin-pivot:hereditare-direct'},
  {'exact_recipient':'https://www.treccani.it/vocabolario/ereditare/',
   'ThLL_ab_hereditas':'https://publikationen.badw.de/en/000924312/000924312%5BCC%20BY-NC-ND%5D%7BThLL%20vol.%2006%2C3%20col.%202389%E2%80%932780%20%28h%E2%80%93hieranthemis%29%7D.pdf#page=131',
   'gaffiot_ab_heres':'https://fr.wikisource.org/wiki/Page:Gaffiot_-_Dictionnaire_illustr%C3%A9_Latin-Fran%C3%A7ais.djvu/750'}),
)

def replay(root,owner,freq,pack):
    c=engine.read(owner);result={}
    for lang,family,n,word,prefix,routes,sources in CASES:
        scope=f'et11:membership:{n}'
        frozen=json.loads(c.execute("select payload from archival_diagnostic where id=?",(scope,)).fetchone()[0])
        assert frozen['word']==word and frozen['language']==lang and (prefix is None or frozen['gloss'].startswith(prefix))
        engine.LANG=lang; engine.FAMILY=f'et11:family:{family}'
        engine.ROWS={scope:(word,f'et11:lexeme:{n}',f'et11:sense:{n}')}
        engine.PATHS=routes
        r=engine.run(root,owner,freq,pack)
        r.pop('historical_primary_references',None)
        r['identity'][0].update(frozen_locator=frozen['locator'],frozen_gloss=frozen['gloss'])
        r['sources']=sources
        result[word]=r
    return {'schema':'stage643-exact-dentition-and-inheritance-sensitivity/1','results':result,'actual_model_changes':0,
            'actual_membership_changes':0,'actual_frequency_changes':0,'globally_certified':0,
            'claim':'All alternatives are exact-language, scope-specific hypotheses. Historical dictionary disagreement is not a verified assignment. The Italian verb is not the French noun héritage and the dentition is not a separate mechanical collective variant.'}

if __name__=="__main__":
    root,owner,freq,pack,out=map(Path,sys.argv[1:])
    out.write_bytes(gzip.compress((json.dumps(replay(root,owner,freq,pack),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
