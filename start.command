#!/bin/sh
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:$PATH"
exec "${LIB:-$HOME/lemo-opuscar}/.venv/bin/python" server.py "$@"
