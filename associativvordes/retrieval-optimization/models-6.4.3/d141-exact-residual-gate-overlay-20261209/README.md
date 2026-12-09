# Stage 6.4.3: exact V181 residual with evidence gates applied (D141)

Rebuilt the physical 46-row residual from the frozen 551-row archive: the prior 48-row D120 worklist minus the two exact documented D122 scopes. The resulting raw JSONL SHA-256 agrees byte-for-byte with the previously published D122 receipt. Maintained separate IDs for every sense, including the other *sally* sense. This is not a full SQLite reconstruction or the residual of the later independent V189 lane.

The evidence overlay was **applied to the worklist**, not to the catalog. It updates the next gate on 16 exact scopes using D116/117 through D140, preserving prior routing and frequency hints. In particular:
- The *stade* “chief town” scope must resolve its lexical reading before the registry check. The textile case preserves the older evidence for the *ostade* tariff hypothesis without treating it as proven. The nautical scope retains its own source path.
- The coercive adjective *coactive* keeps competing documented derivational paths and cannot inherit the joint-action adjective analysis.
- Proposed rejections for *neif* and dessert *void* remain noncanonical. No protected membership change and no typed frequency or rank change.

There are **21 exact records in 11 registry-dependency batches**, sorted by how many could benefit from a verified registry decision. The largest is the eight-scope English *stabulum* batch. The German *praepositio*, English *praecognitio* and English *stadium* batches each contain two. This grouping limits repeat searches, not the scope of completion criteria. All 46 unresolved rows remain visible.

## Reproduce

From a checkout containing the pinned source commit, assemble an input dictionary keyed as in `sources.json` using Git bytes. Then verify against the original V181 replay archive, without executing the archive code:

```sh
python3 - REPO sources.json inputs.json <<'PY'
import json, subprocess, sys
repo, manifest, out = sys.argv[1:]
m = json.load(open(manifest))
files = {name:subprocess.check_output(
    ['git','-C',repo,'show',m['commit']+':'+path]).decode('utf-8')
    for name,path in m['paths'].items()}
with open(out,'w',encoding='utf-8') as f: json.dump(files,f,ensure_ascii=False)
PY
python3 replay.py V181_ARCHIVE inputs.json out-a
python3 replay.py V181_ARCHIVE inputs.json out-b
diff -qr out-a out-b
```

Both runs matched before publication. A deliberately edited evidence receipt was rejected before creating any output. The result is a research worklist, not a normative index or an acceptance claim.
