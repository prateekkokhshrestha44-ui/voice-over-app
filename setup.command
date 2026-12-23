#!/bin/sh
# Installs Voice Over on an Apple-chip Mac. Everything goes in this folder, except the "My voice" model (~/.cache/huggingface).
cd "$(dirname "$0")" || exit 1
fail() { echo; echo "Setup stopped: $1"; exit 1; }
[ "$(uname -s)" = Darwin ] || fail "this file is for Mac. On Windows, use setup.bat."
[ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ] || fail "this app needs a Mac with an Apple chip (M1 or newer)."
[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ] || fail "this app needs macOS 14 or newer."
[ "$(df -g . | awk 'NR==2{print $4}')" -ge 8 ] || fail "please free up some space first. Setup needs about 8 GB."
echo "Setting up Voice Over. It downloads about 4.5 GB, so it can take a while. You can run it again if it stops."
export UV_INSTALL_DIR="$PWD/.tools" UV_NO_MODIFY_PATH=1 UV_PYTHON_INSTALL_DIR="$PWD/.tools/python"
UV="$UV_INSTALL_DIR/uv"
echo; echo "1 of 4: Python"
[ -x "$UV" ] || curl -LsSf https://astral.sh/uv/0.14.0/install.sh | sh || fail "could not download the installer. Check the internet connection."
[ -x .venv/bin/python ] || "$UV" venv --python 3.13 --managed-python .venv || fail "could not install Python."
echo; echo "2 of 4: software"
"$UV" pip install --python .venv/bin/python -r requirements.txt || fail "could not install the software."
echo; echo "3 of 4: ready-made voices (500 MB)"
.venv/bin/python download_models.py || fail "could not download the voices."
echo; echo "4 of 4: My voice (3.1 GB)"
.venv/bin/python clone_worker.py --download || fail "could not download the My voice model."
echo; echo "Checking that it works"
.venv/bin/python smoke_test.py || fail "the test voice over did not work."
chmod +x start.command
echo; echo "Voice Over is ready. Double-click start.command to open it."
