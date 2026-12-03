"""Confirm the Italian anatomical noun without borrowing the English donor history."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="tendine-anatomical-formation"
SOURCE=("tend-tendine-treccani.html","e5a668b0a7c2ffcfd1308704c7f02326d1b84d0d7e9b292c9dfa642432e3c485",
        "https://www.treccani.it/vocabolario/tendine/",
        ("*tendo -dĭnis, der. di tendĕre","in anatomia, organo di tessuto connettivo"))
CASES={
    "11913":Case("tend","it","tendine","noun",0,"tendon, sinew",(SOURCE,),None,
        ("n47751",),"tendo, tendinis","latin-pivot:tendo-tendinis",
        "Treccani explicitly distinguishes reconstructed post-classical anatomical noun tendo, tendinis from classical verb tendere; the pinned Lewis and Short verb is the base only, not a homographic noun citation. Do not assign precise first attestation, transfer the English tendon donor history, or conflate the anatomical term with later formations.",
        exact_native_article_sha256="d5feb7b80c13b9dcef305f6f704d89233f3e3000c6b92701a3684f1f628c3cf1"),
}
HISTORICAL={"n47751":("tendo",b'<pos>v. a. and n.</pos>',b'>to stretch</hi>')}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
