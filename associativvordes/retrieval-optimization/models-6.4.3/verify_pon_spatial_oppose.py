"""Attest the physical placement reading, not the unrelated modern sense selection."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="pon-spatial-oppose"
SOURCE=("pon-oppose-ah.html","e82d2ef8b94509dd91655bcdd9a082955bbb37e2e205a03103e6f10f7c8c3428",
        "https://ahdictionary.com/word/search.html?q=opposer",
        ("To set as an opposite in position","opposer, alteration","oppōnere, to oppose (ob-, against"))
CASES={
    "9140":Case("pon","en","oppose","verb",3,"To place in front of, or over against; to set opposite; to exhibit.",(SOURCE,),None,
        ("n32806",),"ob-","prefix:against:ob",
        "Anchor only the archived sense of putting something opposite. The French form was influenced by poser but inherits the Latin compound, not a fresh English formation; no evidence transfer to other senses.",
        exact_native_article_sha256="a0c679cd6c1f9fd6dd08ac8b368702ec1e9a77ce7a5760faaa6dc2d6ef4f0d16"),
}
HISTORICAL={"n32806":("oppono",b'<etym>ob-pono</etym>',b'>place against</hi>',b'>station before</hi>')}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
