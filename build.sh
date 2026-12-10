#!/usr/bin/env bash
# Render the application documents. Run ./build.sh --help for examples.
set -euo pipefail

# ------------------------------------------------------------------------------
function main() {
  local script_dir executable
  local -a runner
  script_dir=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)

  for executable in python3 python py; do
    command -v "$executable" >/dev/null 2>&1 || continue
    runner=("$executable")
    if [[ $executable == py ]]; then
      runner+=(-3)
    fi
    if "${runner[@]}" -c 'import sys; sys.exit(sys.version_info < (3, 8))' \
      2>/dev/null; then
      exec "${runner[@]}" "$script_dir/scripts/render.py" "$@"
    fi
  done

  printf '%s\n' 'Install Python 3.8 or later and put it on PATH.' >&2
  return 127
}

main "$@"
