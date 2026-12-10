"""One exact source pass for retained owner-archive ranks and the FUND roster."""
from pathlib import Path
import re,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'d191-de-recorded-native'))
import compile as c
# Retain FUND's political singular/plural and also any Fundus token as an
# extra upper-bound witness, even though no anatomical scope is assigned.
c.SPECS={'fund:de:latin-pivot:fundamentum':{'fundi':'fundi(?:s|n|nen|innen)?$|^fundu[sz]$'}}
c.FLAT={**c.SPECS['fund:de:latin-pivot:fundamentum'],
        'desinvestition':r'desinvesti[tz]ion','attraktivieren':r'attra[kc]tivier',
        'dekomponieren':r'de[ck]omponier'}
c.PAT=re.compile('|'.join(f'(?:{e})' for e in c.FLAT.values()))
if __name__=='__main__':
 web,sub,wheel,approved,out=map(Path,sys.argv[1:])
 y=c.scan(web,sub,wheel,approved)
 out.write_text(c.J(y)+'\n')
 print([(k,z['upper']) for k,z in y['targets'].items()])
