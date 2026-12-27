"""Names and counts only. Limited to published RNC grade tables, not global lexical coverage."""
import re,pathlib,urllib.parse,urllib.request,html,json,hashlib,collections
m=json.load(open('r60-private-national-words.local.json'));matrix={};ars={}
for cat,part in [('nouns','n'),('verbs','v')]:
 u='https://sensefreq.ruslang.ru/w/RNC%20('+cat+')';b=urllib.request.urlopen(u,timeout=30).read();pathlib.Path('r68-ru-'+cat+'.local.html').write_bytes(b);s=b.decode();refs={};suffix='/w/RNC ('+cat+')/'
 for href,title in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([^<>]+)</a>',s,re.I):
  href=urllib.parse.unquote(html.unescape(href));w=html.unescape(title).strip()
  if suffix in href and href.rsplit('/',1)[1]==w:refs[w.casefold()]=True
 if not refs:
  print('dictionary links html samples',re.findall(r'<a[^>]+href=[^>]+>[^<>]+</a>',s)[:7])
 matches={t:sorted(w for w in v['lemmas']['ru'] if w.casefold() in refs) for t,v in m.items() if t.endswith('-'+part)}
 matches={t:ws for t,ws in matches.items() if ws}
 matrix.update(matches);ars[part]=dict(national_headwords=len(refs),matched_targets=len(matches),symbol_rows=sum(map(len,matches.values())),unique_matching_headwords=len(set(w for ws in matches.values() for w in ws)),source_sha=hashlib.sha256(b).hexdigest(),url=u);print(part,ars[part])
pathlib.Path('r68-ru-exact-target-hits.PRIVATE.json').write_text(json.dumps(matrix,ensure_ascii=False,sort_keys=True));pathlib.Path('r68-sensefreq-aggregate.json').write_text(json.dumps(ars,sort_keys=True,indent=2)+'\n')
