#!/usr/bin/env bash
# Sanity-check security/release-exceptions.yaml (or the file given as $1).
#
# Fails if any entry is missing `id`, `paths`, `expired_at`, or a non-empty
# `statement`, or if `expired_at` isn't a YYYY-MM-DD date at most MAX_DAYS
# (default 180) days from today. Already-expired entries are not an error
# here: Trivy stops honoring them, so the gate reports the finding again.
#
# Needs mikefarah yq v4, jq, and GNU date (all on GitHub's Ubuntu runners).
# TODAY can be set (YYYY-MM-DD) to make results reproducible in tests.
set -euo pipefail

file="${1:-security/release-exceptions.yaml}"
max_days="${MAX_DAYS:-180}"
today="${TODAY:-$(date -u +%F)}"
latest="$(date -u -d "${today} +${max_days} days" +%F)"

# Every Trivy ignore section, so entries can't dodge the check by living in a
# section other than `vulnerabilities`.
problems="$(
  yq -o=json '.' "${file}" | jq -r --arg latest "${latest}" '
    if type != "object" then "top level must be a mapping"
    else
      (keys - ["vulnerabilities", "misconfigurations", "secrets", "licenses"]
        | map("unknown top-level key: \(.)") | .[]),
      (to_entries[] | .key as $section
        | if (.value | type) != "array" then "\($section) must be a list"
          else .value | to_entries[] | (.key as $i | .value as $e
            | "\($section)[\($i)] (\($e.id // "no id"))" as $where
            | (if ($e.id // "" | tostring) == "" then "\($where): missing id" else empty end),
              (if ($e.paths | type) != "array" or ($e.paths | length) == 0
                 then "\($where): missing paths" else empty end),
              (($e.expired_at // "" | tostring) as $d
                | if $d == "" then "\($where): missing expired_at"
                  elif ($d | test("^[0-9]{4}-[0-9]{2}-[0-9]{2}$") | not)
                    then "\($where): expired_at \($d) is not YYYY-MM-DD"
                  elif $d > $latest
                    then "\($where): expired_at \($d) is after \($latest)"
                  else empty end),
              (if ($e.statement // "" | tostring | test("\\S")) | not
                 then "\($where): missing statement"
                 else empty end))
          end)
    end'
)"

if [ -n "${problems}" ]; then
  echo "${file} has problems:" >&2
  sed 's/^/  /' <<<"${problems}" >&2
  exit 1
fi
echo "${file}: OK ($(yq '[.[] | .[]] | length' "${file}") entries, expiries <= ${latest})"
