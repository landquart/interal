"""Finite exact Spanish extension; the prior German/Russian/Spanish pilot is unchanged."""
from argparse import ArgumentParser
from pathlib import Path
import review_native_branches as core

APPROVED={
 "ced.acces":("es","accesible","2507","ced","n318 n352","The target defines the property of being accessible and explicitly derives from accesible. The -ibilidad nominal derivation keeps the established acces- outcome from accessus/accedere."),
 "err.errar":("es","errar","3952","err","n16181","The noun expressly names the act/effect of errar; the source directly segments it, preserving the root of Latin errare."),
 "err.erroneo":("es","erróneo","3956","err","n16183 n16181","The nominal reading explicitly concerns the property of being erroneous, named after the certified erróneo. Stress movement does not remove the preserved err- root."),
 "form.formula":("es","fórmula","4454","form","n18602","Both the retained formula carrier and its exact meaning are stated in the verb's source article. The historical Latin formula is a diminutive of forma."),
 "frag.fragil":("es","frágil","4522","fract","n18687 n18704","The new verb explicitly means making something fragile, with frágil named as its base. The fragil- carrier is preserved despite normal loss of the stress accent."),
 "fund.profundo":("es","profundo","4628","fund","n38648 n19052","The exact device measures depth. The explicit documented profundo component and Latin profundus/fundus anchor preserve profund- before the measuring component."),
 "jac.objeto":("es","objeto","5629","ject","n31628 n25153","The checked noun/adjective readings explicitly refer to concrete objects as their component, not a goal or intent. The dictionary names objeto; the archived path through obiectum/obicere preserves objet-."),
 "mir.maravilloso":("es","maravilloso","7484","mir","n29213","The sole adverb gloss explicitly uses maravilloso; regular feminine maravillosa carries the same maravillos- in the construction with -mente."),
 "tend.intencional":("es","intencional","11906","tend","n24136 n47751","The exact manner-of-intent reading expressly names intencional; the entire adjective is retained. The bound Latin historical branch is intendere from tendere."),
 "tend.tendon":("es","tendón","11894","tend","n47751","Both medical terms explicitly identify a tendon, and the same article names tendón as the base. The observed tendin- combined form preserves tend-, not a different word bearing an accidental substring."),
 "trah.tractor":("es","tractor","12183","tract","n48665","Both readings explicitly name the exact vehicle noun tractor, not another sense of pulling. The loan path to tractus of trahere and the clearly retained full carrier are separate from the model and frequency."),
 "vac.vacacion":("es","vacación","12328","vac","n50047 n50065","The verb explicitly means taking a vacation and is segmented from vacación; vacacion- preserves the entire base apart from regular stress marking."),
}
SLOTS={
 "ced.acces":[("accesibilidad",93870,(0,),"acces")],
 "err.errar":[("errancia",998807,(0,),"err")],
 "err.erroneo":[("erroneidad",1017537,(0,),"err")],
 "form.formula":[("formulear",992171,(0,),"formul")],
 "frag.fragil":[("fragilizar",1009397,(0,),"fragil")],
 "fund.profundo":[("profundímetro",61809,(0,),"profund")],
 "jac.objeto":[("objetofilia",1002050,(0,),"objet"),("objetoteca",1017615,(0,),"objet"),("objetófilo",1002049,(0,),"objet")],
 "mir.maravilloso":[("maravillosamente",107703,(0,),"maravillos")],
 "tend.intencional":[("intencionalmente",1005951,(0,),"intencional")],
 "tend.tendon":[("tendinitis",86766,(0,),"tend"),("tendinosis",999449,(0,),"tend")],
 "trah.tractor":[("tractorada",782574,(0,),"tractor"),("tractorista",998251,(0,),"tractor")],
 "vac.vacacion":[("vacacionar",858350,(0,),"vacacion")],
}

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","diagnostic","approved","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    core.BRANCHES=APPROVED;core.TARGETS=SLOTS;core.SUPPLEMENT={}
    core.run(a.work,a.diagnostic,a.approved,a.lewis,"native-extra-es")
