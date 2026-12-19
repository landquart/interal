#!/usr/bin/env bash
set -euo pipefail
# Do not run this in the normal worktree: use an isolated partial clone with a verified main ref.
: "${1:?isolated repo path}" "${2:?Stage 8 export folder}"
repo=$(realpath "$1"); exportdir=$(realpath "$2"); prefix='audit/italian-news-stage8-20261219'; branch='audit/italian-news-stage8-20261219'; origin='3470c066dd3809b85f80832c31416afded5532f0'
GIT=(git -C "$repo")
[[ "$repo" != "$exportdir" ]]; [[ "$("${GIT[@]}" rev-parse --show-toplevel)" == "$repo" ]]
[[ "$("${GIT[@]}" rev-parse refs/remotes/origin/main)" == "$origin" ]]
[[ "$("${GIT[@]}" config remote.origin.url)" == 'https://github.com/landquart/interal.git' ]]
[[ ! -e "$repo/$prefix" ]]; ! "${GIT[@]}" rev-parse --verify --quiet "refs/heads/$branch" >/dev/null
[[ -f "$exportdir/metadata/runtime_consumer_receipt.json" ]]; [[ -f "$exportdir/metadata/export_receipt.json" ]]
"${GIT[@]}" read-tree "$origin"
mkdir -p "$repo/$prefix/metadata" "$repo/$prefix/scripts"
for f in 'italian_news.lemma.cleaned_ipm6.json' 'italian_news.full.tsv' 'italian_news.denominators.tsv' LICENSES.md; do cp "$exportdir/$f" "$repo/$prefix/$f"; done
for f in 'export_receipt.json' 'quality_report.json' 'source_provenance_receipt.json' 'stage00_original_inputs.sha256' 'original_source_and_input_checksums.tsv' 'exclusion_log_catalog.json' 'tool_and_model_versions.json' 'runtime_consumer_receipt.json' 'runtime_dependency_receipt.json'; do cp "$exportdir/metadata/$f" "$repo/$prefix/metadata/$f"; done
for f in 'export_italian_news.py' 'check_repository_consumers.mjs' 'prepare_local_experimental_branch.sh'; do cp "$exportdir/scripts/$f" "$repo/$prefix/scripts/$f"; done
cat > "$repo/$prefix/README.md" <<'TXT'
# Italian news frequencies for Interal — experimental research export

Data, provenance, source licence restrictions and checked experimental import only. See LICENSES.md and metadata/quality_report.json. The included ranked JSON matches the current Interal parser. The included TSV preserves the full count/IPM table. Individual exclusion/address registers are kept in the accompanying private Stage 8 validation archive and are not necessary to import the list. This directory is intentionally outside production frequency-source discovery/registry paths. No index file, production source config, runtime module or default branch is modified.

The original Stage 7 blind acceptance did not meet both predeclared confidence thresholds. Address-specific corrections are documented in the quality report and no updated blind benchmark has been run. Do not treat this experimental copy as release approval.
TXT
(cd "$repo/$prefix" && find . -type f ! -name SHA256SUMS.txt -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS.txt)
"${GIT[@]}" add -f -- "$prefix"
mapfile -t changes < <("${GIT[@]}" diff --cached --name-status "$origin")
[[ ${#changes[@]} -ge 12 ]]
for x in "${changes[@]}"; do [[ "$x" == $'A\t'"$prefix/"* ]] || { printf 'Unexpected entry %s\n' "$x" >&2; exit 1; }; done
# Fixed metadata makes this packaging commit reproducible with the same bytes and Git version.
export GIT_AUTHOR_NAME='Interal experimental build' GIT_AUTHOR_EMAIL='build@interal.invalid' GIT_COMMITTER_NAME='Interal experimental build' GIT_COMMITTER_EMAIL='build@interal.invalid' GIT_AUTHOR_DATE='2026-12-19T13:40:00Z' GIT_COMMITTER_DATE='2026-12-19T13:40:00Z'
tree=$("${GIT[@]}" write-tree --missing-ok)
built=$(printf '%s\n\n%s\n' 'Prepare verified experimental Italian press frequency export' 'Retain the complete addressed Stage 7 input. Keep the export outside production registry paths; no publication or acceptance claim.' | "${GIT[@]}" -c commit.gpgsign=false commit-tree "$tree" -p "$origin")
"${GIT[@]}" update-ref "refs/heads/$branch" "$built"
"${GIT[@]}" symbolic-ref HEAD "refs/heads/$branch"
[[ "$("${GIT[@]}" rev-parse "$built^")" == "$origin" ]]
[[ "$("${GIT[@]}" rev-parse "$built:associativvordes/js/config-frequency-sources.js")" == "$("${GIT[@]}" rev-parse "$origin:associativvordes/js/config-frequency-sources.js")" ]]
"${GIT[@]}" show "$built:$prefix/italian_news.lemma.cleaned_ipm6.json" | cmp - "$exportdir/italian_news.lemma.cleaned_ipm6.json"
python3 - "$repo" "$exportdir" "$prefix" "$branch" "$origin" "$built" <<'PY'
import json,subprocess,sys
from pathlib import Path
repo,d,p,b,base,sha=sys.argv[1:];dest=Path(d)/'metadata/local_experimental_branch.json'
r=subprocess.check_output(['git','-C',repo,'diff-tree','--no-commit-id','--name-status','-r',base,sha],text=True)
changes=[v.split('\t',1) for v in r.splitlines()]
assert changes and all(x=='A' and y.startswith(p+'/') for x,y in changes)
row=dict(project='landquart/interal',experimental_local_branch=b,base_commit=base,local_commit=sha,delivery_directory=p,files_added=len(changes),file_paths=[y for _,y in changes],no_remote_ref_written=True,no_remote_CI=True,production_frequency_registry_unchanged=True,changed_existing_or_production_files=0)
with dest.open('x',encoding='utf-8') as f:f.write(json.dumps(row,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print(json.dumps(row,ensure_ascii=False))
PY
