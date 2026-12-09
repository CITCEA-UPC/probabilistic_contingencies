#!/usr/bin/env bash
set -euo pipefail

# The BSC texlive/20260813 module adds this directory to PATH.
export PATH="/gpfs/apps/MN5/GPP/TEXLIVE/20260813/bin/x86_64-linux:$PATH"
# The shared installation's TEXMFHOME points into the shared installation.
export TEXMFHOME="$HOME/texmf"

exec latexmk "$@"
