#!/bin/sh
cd "$(dirname "$0")" || exit 1
export PATH="$PATH:/opt/homebrew/bin"
for PY in .venv/bin/python "${LIB:-$HOME/lemo-opuscar}/.venv/bin/python"; do
  [ -x "$PY" ] && "$PY" -c "import importlib.util as u, sys; sys.exit(not (u.find_spec('kokoro_onnx') and u.find_spec('soundfile')))" && exec "$PY" server.py "$@"
done
echo "Voice Over is not set up yet. Please run setup.command first."
