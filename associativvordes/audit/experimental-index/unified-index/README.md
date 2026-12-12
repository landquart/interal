# Unified associative index (development)

The [unified index workflow](../../../../.github/workflows/interal-unified-index.yml)
produces **one standalone file**: `interal-associative-index.sqlite`. Download the
`interal-associative-index` artifact from a successful run. GitHub Actions wraps
it in a ZIP for transport; the ZIP contains only that SQLite file. The SQLite
file exceeds GitHub's normal Git blob limit, so the repository tracks the build
and its pinned inputs, and GitHub Actions hosts the generated file as an
artifact for the successful run. GitHub Actions retention applies.

* The experimental IPM checkpoint at
  `f355ca45665d5e42a1acb830c052c2be3fe7b2b8` provides the verified source observations,
  bounds, current rankings and their history.
* The national checkpoint at `9e0e5c8cde379d98938f00222ff68ad0eff2936b`
  provides the development formation evidence. Its latest scope view is
  `stage643_v403_effective_scope_formation`. It doesn't admit new canonical
  memberships and doesn't override the IPM profile's ranks.
* `interal_unified_index_provenance` records both immutable inputs.
  `ipm_lexeme_source` retains all 56,650 pairs, including 116 without upper
  bounds and five open ruWaC pairs. Unavailable frequencies are not zero.

The build validates the immutable SQLite hashes, checks that shared structural
identities agree, verifies the copied national rows and effective view, and
opens the combined database independently. CI builds twice and compares the
SQLite files byte for byte. The public calculator, production data and raw
source files are unchanged.
