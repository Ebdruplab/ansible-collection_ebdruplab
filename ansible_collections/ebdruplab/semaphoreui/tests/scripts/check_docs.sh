#!/usr/bin/env bash
# Check the modules next to this script, in a checkout or an installed collection.
set -euo pipefail

collection_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export ANSIBLE_COLLECTIONS_PATH="$(cd "$collection_dir/../../.." && pwd)"
export ANSIBLE_COLLECTIONS_SCAN_SYS_PATH=false

modules=()
for file in "$collection_dir"/plugins/modules/*.py; do
  [[ -f "$file" && "$file" != */__init__.py ]] || continue
  name="${file##*/}"
  modules+=("ebdruplab.semaphoreui.${name%.py}")
done
if (( ${#modules[@]} == 0 )); then
  echo "No Semaphore UI modules found in $collection_dir." >&2
  exit 1
fi

# Ansible can warn about a missing plugin and still return success.
# Use one batch for each format instead of starting Ansible for each module.
ansible-doc -t module --json "${modules[@]}" | python3 -c '
import json
import sys

docs = json.load(sys.stdin)
missing = [name for name in sys.argv[1:] if not (docs.get(name) or {}).get("doc")]
if missing:
    sys.exit("Missing module documentation for " + ", ".join(missing))
' "${modules[@]}"
ansible-doc -t module "${modules[@]}" >/dev/null
printf 'Validated documentation for %d Semaphore UI modules.\n' "${#modules[@]}"
