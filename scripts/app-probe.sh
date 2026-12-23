#!/usr/bin/env bash
#
# MIT License
#
# Copyright (c) 2026 Roberto Leinardi
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#
# Tries each thing the reviewer does on pull request PR, as the App, and writes one table row per
# attempt. READ_TOKEN has contents: read, WRITE_TOKEN has contents: write; the rest is the same.
# A refused call is a result, not a failure: only a broken setup fails the script.

set -euo pipefail

: "${PR:?}" "${READ_TOKEN:?}" "${WRITE_TOKEN:?}" "${GITHUB_REPOSITORY:?}" "${GITHUB_STEP_SUMMARY:?}"
[[ "${PR}" =~ ^[0-9]+$ ]] || { echo "::error::pr must be a number" >&2; exit 1; }

readonly PULL="repos/${GITHUB_REPOSITORY}/pulls/${PR}"
err="$(mktemp)"

row() { printf '| %s | %s | %s |\n' "$1" "$2" "$3" | tee -a "${GITHUB_STEP_SUMMARY}"; }

# try <label> <read|write> <gh api arguments...>: one row, and the call's output in OUT.
try() {
	local label="$1" kind="$2" token="${READ_TOKEN}" result=ok
	shift 2
	[[ "${kind}" == write ]] && token="${WRITE_TOKEN}"
	if ! OUT="$(GH_TOKEN="${token}" gh api "$@" 2>"${err}")"; then
		result="refused: $(tr '\n|' '  ' <"${err}" | cut -c1-200)"
		OUT=""
	fi
	row "${label}" "contents: ${kind}" "${result}"
}

decision() {
	sleep 5
	GH_TOKEN="${READ_TOKEN}" gh pr view "${PR}" --repo "${GITHUB_REPOSITORY}" \
		--json reviewDecision,mergeStateStatus --jq '"\(.reviewDecision) / \(.mergeStateStatus)"'
}

review() {
	jq -n --arg event "$1" --arg body "$2" --argjson comments "$3" \
		'{event: $event, body: $body, comments: $comments}'
}

payload="$(mktemp)"
inline='[{"path": "probe.txt", "line": 1, "side": "RIGHT", "body": "Probe: inline comment."}]'

echo "| Attempt | Token | Result |
| --- | --- | --- |" | tee -a "${GITHUB_STEP_SUMMARY}"
row "Review decision / merge state before" "-" "$(decision)"

review COMMENT "Probe: older review." "${inline}" >"${payload}"
try "Post a review with an inline comment" read --method POST "${PULL}/reviews" --input "${payload}"
[[ -n "${OUT}" ]] || { echo "::error::no review to continue with" >&2; exit 1; }
review_id="$(jq -r .id <<<"${OUT}")"
review_node="$(jq -r .node_id <<<"${OUT}")"

try "React to the pull request" read --method POST \
	"repos/${GITHUB_REPOSITORY}/issues/${PR}/reactions" -f content=eyes

# shellcheck disable=SC2016 # GraphQL variables, not shell ones
threads='query($owner: String!, $repo: String!, $pr: Int!) {
  repository(owner: $owner, name: $repo) { pullRequest(number: $pr) { reviewThreads(last: 50) { nodes {
    id comments(first: 1) { nodes { pullRequestReview { databaseId } } } } } } } }'
try "Read the review threads" read graphql -f query="${threads}" -F pr="${PR}" \
	-f owner="${GITHUB_REPOSITORY%/*}" -f repo="${GITHUB_REPOSITORY#*/}"
thread="$(jq -r --argjson id "${review_id}" '[.data.repository.pullRequest.reviewThreads.nodes[]
  | select(.comments.nodes[0].pullRequestReview.databaseId == $id) | .id][0] // ""' <<<"${OUT:-null}")"
[[ -n "${thread}" ]] || { echo "::error::the review's thread was not found" >&2; exit 1; }

# shellcheck disable=SC2016
resolve='mutation($id: ID!) { resolveReviewThread(input: {threadId: $id}) { thread { isResolved } } }'
try "Resolve a thread" read graphql -f query="${resolve}" -f id="${thread}"
try "Resolve a thread" write graphql -f query="${resolve}" -f id="${thread}"

review COMMENT "Probe: newer review." '[]' >"${payload}"
try "Post a newer review" read --method POST "${PULL}/reviews" --input "${payload}"

# shellcheck disable=SC2016
hide='mutation($id: ID!) { minimizeComment(input: {subjectId: $id, classifier: OUTDATED}) {
  minimizedComment { isMinimized minimizedReason } } }'
try "Hide the older review as outdated" read graphql -f query="${hide}" -f id="${review_node}"
if [[ -z "${OUT}" ]]; then
	try "Hide the older review as outdated" write graphql -f query="${hide}" -f id="${review_node}"
fi

review REQUEST_CHANGES "Probe: changes requested." '[]' >"${payload}"
try "Request changes" read --method POST "${PULL}/reviews" --input "${payload}"
row "Review decision / merge state" "-" "$(decision)"

for kind in read write; do
	review APPROVE "Probe: approved with contents: ${kind}." '[]' >"${payload}"
	try "Approve" "${kind}" --method POST "${PULL}/reviews" --input "${payload}"
	row "Review decision / merge state" "contents: ${kind}" "$(decision)"
	[[ -n "${OUT}" ]] || continue
	try "Dismiss that approval" read --method PUT \
		"${PULL}/reviews/$(jq -r .id <<<"${OUT}")/dismissals" -f message="Probe: dismissed."
	row "Review decision / merge state" "-" "$(decision)"
done
