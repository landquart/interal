"""Attest independent assignment and activation groups from primary recipient sources."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="parallel-sign-ag-assign-activar-readings"
EN=("sign-assign-ah.html","1ea493210d12967ce5304a79af3c688dba469d772ed53dd79b5488ede26c3271",
 "https://ahdictionary.com/word/search.html?q=assign",("set apart for a particular purpose","assignāre : ad-","signāre, to mark"))
FR=("sign-assigner-academie.html","b3cb170eec5c8569ca1da5e6f963e87240aa7bcaf64663bdb88f430bf4bff1a4",
 "https://www.dictionnaire-academie.fr/article/A9A2851",("Donner, attribuer d’autorité à quelqu’un","assignare, « attribuer »"))
FRH=("sign-assigner-cnrtl.html","a6214eefed8d7ae475f1c273f1904769625652afeef51818202c444eb87cee64",
 "https://www.cnrtl.fr/etymologie/assigner",("attribuer (un bien) à qqn pour sa part","assignare « attribuer »"))
ES=("ag-activar-student.html","8c43a8fce2ab00af5190b4565ec648f3b0aa2bcaba967cfae6a214d0c023608b",
 "https://temporalweb.asale.org/diccionario-estudiante/activar",("Hacer que aumente la velocidad o intensidad",))
ESH=("ag-activar-tdhle.html","9ebcd7a3f78a2145d15d1341cf761159fefd15aae34dca20b069f6d55e610aa3",
 "https://temporalweb.asale.org/tdhle/activar",("De activo","Avivar, excitar, mover, acelerar","activar la vegetación"))
CASES={
 "10633":Case("sign","en","assign","verb",0,"To designate or set apart (something) for some purpose.",
  (EN,),("n4067",),("n4067",),"ad-","prefix:direction:ad",
  "The modern designation sense continues the assignment or allotment role explicitly attested in Latin assigno I.A, also written adsigno. The documented earliest prefix is ad-, not a modern surface split."),
 "10661":Case("sign","fr","assigner","verb",0,"to assign",
  (FR,FRH,EN),("n4067",),("n4067",),"ad-","prefix:direction:ad",
  "The French allocation verb is independently documented from classical assignare. The medieval Latin legal summons branch is a different reading and is not included."),
 "1608":Case("ag","es","activar","verb",0,"to activate (to encourage development or induce increased activity; to stimulate)",
  (ES,ESH),("n620","n1605"),("n620","n1605"),"-iv","latin-pivot:activus",
  "The Spanish stimulation sense is separately documented through activo and Latin activus from ago. The later Spanish verbalization is not the first formation; do not extend to an unrelated regional borrowed usage or actuar."),
}
HISTORICAL={
 "n4067":("assigno",b'>ads-</orth>',b'>to mark out</hi>',b'>allot</hi>'),
 "n620":("actiuus",b'<etym>ago</etym>',b'Active'),
 "n1605":("ago",b'<pos>v. a.</pos>',b'actum'),
}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
