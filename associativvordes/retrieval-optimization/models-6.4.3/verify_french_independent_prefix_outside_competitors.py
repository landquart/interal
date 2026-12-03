"""Keep exact modern independent prefix competitors out of the wrong model, without granting membership."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from collections import Counter,defaultdict
import gzip,json,re
from inventory_model_frequency_scopes import dump,digest
from verify_english_gcide_first_models import load
from scan_all_documented_model_neighbors import norm

FR_PIN="224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7"
# The first column of each record below is the proven model IN COMPETITION,
# not an authorization to include a candidate in a different family.
R={
 "photoréactif":("ag:fr:prefix:back:re","adj","photo- + réactif","photo-",None),
 "suractif":("ag:fr:latin-pivot:activus","adj","sur- + actif","sur-",None),
 "incivique":("civ:fr:latin-pivot:ciuicus","adj","in- + civique","in-",None),
 "superfluide":("flu:fr:latin-pivot:fluidus","adj","super- + fluide","super-",None),
 "ultranationalisme":("nasc:fr:latin-pivot:natio","noun","ultra- + nationalisme","ultra-",None),
 "rétropédalage":("ped:fr:latin-pivot:pedalis","noun","rétropédaler + -age","rétro-",("rétropédaler","verb","rétro- + pédaler")),
 "prépositionner":("pon:fr:latin-pivot:positio","verb","pré- + positionner","pré-",None),
 "déréglementer":("regul:fr:ment","verb","dé- + réglementer","dé-",None),
 "préinscription":("scrib:fr:prefix:direction:in","noun","pré- + inscription","pré-",None),
 "métastable":("st:fr:latin-pivot:stabilis","adj","méta- + stable","méta-",None),
 "substructure":("struct:fr:latin-pivot:structura","noun","sub- + structure","sub-",None),
 "atemporel":("tempor:fr:latin-pivot:temporalis","adj","a- + temporel","a-",None),
 "inintentionnel":("tend:fr:prefix:direction:in","adj","in- + intentionnel","in- (negative)",None),
 "inintentionnellement":("tend:fr:prefix:direction:in","adv","inintentionnel + -ment","in- (negative)",("inintentionnel","adj","in- + intentionnel")),
 "télédistribution":("tribu:fr:prefix:apart:dis","noun","télé- + distribution","télé-",None),
 "antirévolutionnaire":("volu:fr:prefix:back:re","adj","anti- + révolutionnaire","anti-",None),
 "déconvolution":("volu:fr:prefix:together:con","noun","dé- + convolution","dé-",None),
 # The next highest-yield source bottleneck is French subtitles. Solve
 # clearly separate formative roles before seeking unnecessary point F.
 "désactiver":("ag:fr:latin-pivot:activus","verb","dés- + activer","dés-",None),
 "insécurité":("cur:fr:prefix:apart:se","noun","in- + sécurité","in- (negative)",None),
 "irrésolution":("solu:fr:prefix:back:re","noun","ir- + résolution","ir- (negative)",None),
 "sous-entendre":("tend:fr:prefix:direction:in","verb","sous- + entendre","sous-",None),
 "décontraction":("trah:fr:prefix:together:con","noun","dé- + contraction","dé-",None),
 "sous-vêtement":("vest:fr:latin-pivot:uestimentum","noun","sous- + vêtement","sous-",None),
 "prérévolutionnaire":("volu:fr:prefix:back:re","adj","pré- + révolutionnaire","pré-",None),
 "aéronaval":("nav:fr:latin-pivot:naualis","adj","aéro- + naval","aéro-",None),
 "réinjection":("jac:fr:prefix:direction:in","noun","ré- + injection or from réinjecter","ré-",("réinjecter","verb","ré- + injecter")),

}
def primary_dictionary(path,queries):
    if digest(path)!=FR_PIN:raise ValueError("unexpected pinned source edition")
    words=set(w for w,p in queries);matches=defaultdict(list)
    p=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(sorted(re.escape(a.encode()) for a in words))+rb')"')
    with gzip.open(path,"rb") as f:
        for j,b in enumerate(f,1):
            if not p.search(b):continue
            r=json.loads(b);word=r.get("word");pos=r.get("pos")
            if (word,pos) not in queries or r.get("lang_code")!="fr":continue
            entries=[a for a in r.get("senses",()) if a.get("glosses") and not a.get("form_of") and not a.get("alt_of")]
            if entries:
                e=r.get("etymology_text") or ""
                if isinstance(e,list):e=" ".join(e)
                clauses=e.split("\n")
                need=queries[word,pos]
                typ=[a["name"] for a in r.get("etymology_templates",[]) if a.get("name") in {"prefix","suffix","affix","af","compound"}]
                # Retain every alternative for exact POS, including a nonmatching
                # homograph; only the one explicit fresh lexical formation is safe.
                matches[word,pos].append((j,sha256(b).hexdigest(),len(entries),any(need in c for c in clauses),typ))
    if j!=404127:raise ValueError("full pinned French edition must be scanned")
    return matches
def run(w,fr):
    table=load(w,"expanded-outside-model-neighbor-spelling-bounds","output_sha256")
    observed={(x["model"],x["word"],x["pos"]):x for x in table}
    queries={(word,r[1]):r[2] for word,r in R.items()}
    for r in R.values():
        if r[-1]:
            a,b,c=r[-1];queries[a,b]=c
    native=primary_dictionary(fr,queries);rows=[];held=Counter()
    for word,(old,pos,literal,prefix,parent) in R.items():
        model="stage643:model:"+old
        if (model,word,pos) not in observed:
            held["not_a_current_outside_candidate_in_that_exact_model"]+=1;continue
        lanes=[(word,pos)]
        if parent:lanes.append(parent[:2])
        ev=[]
        for key in lanes:
            a=native[key]
            if len(a)!=1 or not a[0][3] or not a[0][4]:break
            ev.append([*key,*a[0][:3],a[0][4]])
        if len(ev)!=len(lanes):
            held["current_prefix_or_exact_POS_requires_more_evidence"]+=1;continue
        rows.append(dict(competing_model=model,language="fr",word=word,POS=pos,current_spelling_key=norm(word),
            independently_named_outside_prefix=prefix,native_loci=ev,new_working_model_not_assigned=True,
            different_first_role_proven_for_this_documentary_exact_native_POS=True,
            no_membership_or_F_granted=True,conserve_other_POS_or_homographs=True,production_changed=False))
    label="french-observed-independent-prefix-excludes-wrong-model"
    q=dict(known_documentary_candidates_narrowly_classified=len(rows),held_reasons=dict(held),frozen_native_pin=FR_PIN,
        linked_outside_spelling_scope_sha256=json.loads((w/"expanded-outside-model-neighbor-spelling-bounds-receipt.json").read_text())["output_sha256"],
        candidate_lexical_role_only_excluded_no_membership_change=True,production_changed=False,
        output_sha256=dump(w/(label+".jsonl.gz"),rows))
    (w/(label+"-receipt.json")).write_text(json.dumps(q,sort_keys=True,indent=2)+"\n");print(q)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--work",type=Path,required=True);p.add_argument("--fr",type=Path,required=True);a=p.parse_args();run(a.work,a.fr)
