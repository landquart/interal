"""Attest the debt-extinguishing branch, not legal mortmain or asset valuation."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="amortir-english-debt-readings"
AH=("amortize-ah.html","7ce6c6dc51817989de921881ff138411ef9413d4151673c1f938e86409bfc7ab",
 "https://ahdictionary.com/word/search.html?q=amortize",("liquidate (a debt","Old French amortir","Latin mors"))
OX=("amortization-ox.html","bb218c3d79c8f995153466f4033790ee62f8a3e84c9f2e8effb596e7606043ad",
 "https://www.oxfordlearnersdictionaries.com/us/definition/english/amortization",("paying back a debt","regular payments"))
FR=("amortir-cnrtl.html","0bfbe57b7e2a4d163f435a261a536c45d2ebf3392674581a1156c0820c994c03",
 "https://www.cnrtl.fr/etymologie/amortir",("de mors, mortis","en remboursant le capital par paiements successifs"))
CASES={
 "901":Case("mor","en","amortize","verb",1,"To wipe out (a debt, liability etc.) gradually or in installments.",
  (AH,FR),None,("n29724",),"ad-","prefix:direction:ad",
  "The debt-extinguishing verb is attested separately from the transfer of property in mortmain and from depreciation. Independent editors agree on the prefixed Old French branch with the Latin death root. The Vulgar Latin form is a reconstruction, not an ordinary attested classical head.",
  exact_native_article_sha256="2af96711889b685e2539fa20facc5ba11a34716434a9522c2fc36960083649e5"),
 "915":Case("mor","en","amortization","noun",0,"The reduction of loan principal over a series of payments.",
  (OX,AH,FR),None,("n29724",),"ad-","prefix:direction:ad",
  "The primary loan reduction sense continues the same historical debt-extinguishing verb branch. The later English nominalization is not the first formation; do not extend to asset depreciation.",
  exact_native_article_sha256="7a9192a41d22328e7460c9b49e48f0a4414ba197030dec08832abbb10d1d54cd"),
}
HISTORICAL={"n29724":("mors",b'root mor',b'death')}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
