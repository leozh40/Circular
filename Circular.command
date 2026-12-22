#!/bin/zsh
set -e
cd "${0:A:h}"
export PATH="/Library/Frameworks/Python.framework/Versions/3.14/bin:$PATH"
export HF_HUB_DISABLE_PROGRESS_BARS=1
export TRANSFORMERS_VERBOSITY=error
echo "  Loading Circular locally…"
exec python3.14 -m scripts.predict019
