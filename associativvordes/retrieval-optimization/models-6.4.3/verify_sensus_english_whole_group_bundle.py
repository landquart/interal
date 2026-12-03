"""Attest the perception senses, not practical judgment or literary emotion."""
from verify_scoped_historical_package import Case,args,run_package

LABEL="sensus-english-whole-group-readings"
ETY=("sensible-ah.html","a086438fb4ac78c8b4b0319393673998ec7b1e2d7e0e447d8c2d8a6eaab60692",
 "https://ahdictionary.com/word/search.html?q=sensible",("from Latin sēnsibilis","from sēnsus, sense"))
ADJ=("sensible-webster.html","17063b268b353c908f2ecda4cf2582c712965f6920231597299f66b6b5247cc8",
 "https://webstersdictionary1828.com/Dictionary/sensible",("Having the capacity of receiving impressions","capable of perceiving"))
NOUN=("sensibility-webster.html","fdf7021e6eef1e0e2840355b75b54c9aa5d8aa949ecc2793e379709926b82278",
 "https://webstersdictionary1828.com/Dictionary/sensibility",("the capacity for feeling or perceiving","a frozen limb has lost its sensibility"))
CURRENT=("sensibility-ah.html","a47c6afcecd1effca0cc87aa0373700570d66590f02cb277e61c4a23180ffbfc",
 "https://ahdictionary.com/word/search.html?q=sensibility",("The ability to perceive stimuli",))
CASES={
 "835":Case("sent","en","sensibility","noun",1,
  "The ability to feel, perceive, or sense; responsiveness to sensory stimuli; sensitivity; also, the degree to which someone or something (especially a sensory organ or tissue) is able to respond to sensory stimuli.",
  (NOUN,CURRENT,ETY),("n43651","n43650"),("n43651","n43650","n43664","n43681"),
  "sensus_deverbal_perception_noun","latin-pivot:sensus",
  "The noun for ability to perceive stimuli is separate from affective and artistic sensibility. Sensibilitas comes from sensibilis, whose documented ancestry is the lexical perception noun sensus from sentio."),
 "836":Case("sent","en","sensible","adj",3,"Able to feel or perceive.",
  (ADJ,ETY),("n43650",),("n43650","n43664","n43681"),
  "sensus_deverbal_perception_noun","latin-pivot:sensus",
  "The capacity to perceive is the active sense of Latin sensibilis, not the passive perceptible sense or the modern good-judgment adjective. The earlier lexical perception noun sensus, not the mere participle, determines the first model."),
}
HISTORICAL={
 "n43651":("sensibilitas",b'<etym>sensibilis</etym>'),
 "n43650":("sensibilis",b'endowed with feeling',b'capable of perceiving'),
 "n43664":("sensus",b'<etym>sentio</etym>',b'the faculty'),
 "n43681":("sentio",b'to discern by the senses'),
}
if __name__=="__main__":
    a=args()
    run_package(a.work,a.native,a.source,a.editors,LABEL,CASES,HISTORICAL)
