#!/usr/bin/env bash
set -euo pipefail

export TREE_SCREENSHOT_WORKSPACE="$RUNNER_TEMP/tree-demo"
export TREE_SCREENSHOT_READY_FILE="$RUNNER_TEMP/tree-ready"
export TREE_SCREENSHOT_DONE_FILE="$RUNNER_TEMP/tree-done"
mkdir -p "$TREE_SCREENSHOT_WORKSPACE/src" "$TREE_SCREENSHOT_WORKSPACE/docs"
printf '# Tree demo\n' > "$TREE_SCREENSHOT_WORKSPACE/README.md"
printf 'export const greeting = "hello";\n' > "$TREE_SCREENSHOT_WORKSPACE/src/index.js"
printf 'export const answer = 42;\n' > "$TREE_SCREENSHOT_WORKSPACE/src/utils.js"
printf '# Guide\n' > "$TREE_SCREENSHOT_WORKSPACE/docs/guide.md"
rm -f "$TREE_SCREENSHOT_READY_FILE" "$TREE_SCREENSHOT_DONE_FILE" "$RUNNER_TEMP/tree-usage.png"

npm test &
test_pid=$!
trap 'kill "$test_pid" 2>/dev/null || true' EXIT
for ((i = 0; i < 120; i++)); do
  if [[ -f "$TREE_SCREENSHOT_READY_FILE" ]]; then
    break
  fi
  if ! kill -0 "$test_pid" 2>/dev/null; then
    wait "$test_pid"
    echo "Tests exited before opening the preview" >&2
    exit 1
  fi
  sleep 1
done
if [[ ! -f "$TREE_SCREENSHOT_READY_FILE" ]]; then
  echo "Timed out waiting for the Tree preview" >&2
  exit 1
fi

# Give the webview renderer time to paint before capturing the isolated X display.
sleep 5
import -window root -strip "PNG24:$RUNNER_TEMP/tree-usage.png"
touch "$TREE_SCREENSHOT_DONE_FILE"
wait "$test_pid"
trap - EXIT
