"""Verify one shared classical compound across distinct family and lexical slots."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="gratifico-english-whole-group-readings"
VERB=("gratify-ah.html","cce4f80533caaaede34e09b2bdc082383a7c59af76894c217bbad235f1d2d6ce",
 "https://ahdictionary.com/word/search.html?q=gratify",("To please or satisfy","grātificārī","grātus, pleasing","-ficārī"))
NOUN=("gratification-webster.html","c8627f1aeb1c7529f11ae740d683f46da55bc9dd2b1b329a419ebf4ac5e71f7d",
 "https://webstersdictionary1828.com/Home?word=gratification",("gratificatio, from gratificor; gratus and facio","act of pleasing, either the mind"))
GLOSS="The act of gratifying or pleasing, either the mind, or the appetite or taste."
CASES={
 "5193":Case("grat","en","gratify","verb",0,"To please.",(VERB,),("n19902",),("n19902","n19903"),
  "-fic-:lexical_compound","latin-pivot:gratifico",
  "The exact pleasing verb historically uses gratificari, where facere is compounded with gratus; do not extend the proof to its reward or indulgence senses."),
 "5195":Case("grat","en","gratification","noun",0,GLOSS,(NOUN,),("n19901","n19903"),("n19901","n19903"),
  "-fic-:lexical_compound","latin-pivot:gratifico",
  "The pleasing action noun is explicitly attested and continues the same first compound as the verb for this family. No lexical frequency is shared."),
 "1184":Case("fac","en","gratification","noun",0,GLOSS,(NOUN,),("n19901","n19903"),("n19901","n19903"),
  "grati-:lexical_compound","latin-pivot:gratifico",
  "The same exact local reading is checked independently in the fac family; relative to facere, the compound adds the gratus constituent. No other family or scope is changed."),
}
HISTORICAL={
 "n19901":("gratificatio",b'<etym>gratificor</etym>'),
 "n19902":("gratifico",b'gratificor'),
 "n19903":("gratificor",b'gratus+',b'facio',b'gratify'),
}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
