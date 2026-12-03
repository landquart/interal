"""Apply the shared part-of-speech floor gate only to the exact dictate verb."""
from argparse import ArgumentParser
from pathlib import Path
from audit_ngml_maintain_exclusive_verbal_frequency import run

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("work","bnc","repo"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.bnc,a.repo,word="dictate",scope="et11:membership:3648",
        original="bnc-document-classical-dictare-exact-recipient-verbs-lexical-floors-plus-disjoint-witnesses",
        output="bnc-document-dictare-context-guarded-verbal-frequency")
