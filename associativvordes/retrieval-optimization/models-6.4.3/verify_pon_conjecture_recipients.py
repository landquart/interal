"""Attest covered conjecture senses without deriving French supposer from modern poser."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="parallel-pon-conjecture-readings"
EN=("pon-suppose-ah.html","ddae992fbf870e4e99586f7baef7bcc02627d8f5b15611df55c1d05f4c531596",
 "https://ahdictionary.com/word/search.html?q=suppose",("uncertain or tentative grounds","alteration (influenced by poser","Medieval Latin suppōnere"))
FR=("pon-supposer-academie.html","fa2525192f31731b2b6bb89df4379a0a3c635721e0f1b65105c25779d5366cb3",
 "https://www.dictionnaire-academie.fr/article/A9S3479",("supponere, « mettre dessous","composé à l’aide de sub"))
FRH=("pon-supposer-cnrtl.html","b0385b55b9f771d3f31abd5509ade12cef0adf68431b3929074df5e33e5cecde",
 "https://www.cnrtl.fr/definition/SUPPOSER",("Faire des conjectures à partir d'éléments réels","supponere (francisé d'apr. poser"))
TARGET=("n46980",)
CASES={
 "9144":Case("pon","en","suppose","verb",0,"To take for granted; to conclude, with less than absolute supporting data; to believe.",
  (EN,FRH),None,TARGET,"sub-","prefix:under:sub",
  "The insufficient-evidence reading is independently attested in American Heritage. The French loan form reflects Late Latin supponere, with assimilated sub-, not a modern independent formation from English pose.",
  exact_native_article_sha256="b312c37dfee9b8340cf51bdd2fdc3783015ec9ad113766389a3d971746eb4de7"),
 "9177":Case("pon","fr","supposer","verb",0,"to suppose, to think, to reckon, to surmise",
  (FR,FRH),None,TARGET,"sub-","prefix:under:sub",
  "The conjecture reading is independently attested as a French development; that sense does not need to be assigned to Classical Latin. The word already goes back to sub-pōno, with phonographic influence of poser, not a separate first derivation from poser.",
  exact_native_article_sha256="c136fd8ddfec46a5794d196b7c9817808c65085f6cc2ad3048aedc11c567c52c"),
}
HISTORICAL={"n46980":("sup-pono",b'>subp-</orth>',b'>set under</hi>')}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
