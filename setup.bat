@echo off
rem Installs Voice Over on Windows. Everything goes in this folder, except the English and Hindi "My voice" model (.cache\huggingface in your user folder).
setlocal
cd /d "%~dp0"
if /i not "%PROCESSOR_ARCHITECTURE%"=="AMD64" (echo This app needs a 64-bit Intel or AMD PC.& goto fail)
if not exist "%SystemRoot%\System32\vcruntime140_1.dll" goto vcredist
if not exist "%SystemRoot%\System32\msvcp140.dll" goto vcredist
echo Setting up Voice Over. It downloads about 7.5 GB, so it can take a while. You can run it again if it stops.
set "UV_INSTALL_DIR=%CD%\.tools"
set "UV_PYTHON_INSTALL_DIR=%CD%\.tools\python"
set "UV_NO_MODIFY_PATH=1"
set "UV_LINK_MODE=copy"
set "PYTHONUTF8=1"
rem a newer PowerShell can leave a setting behind that breaks the built-in one
set "PSModulePath="
set "UV=%UV_INSTALL_DIR%\uv.exe"
echo.
echo 1 of 4: Python
if not exist "%UV%" powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/0.14.0/install.ps1 | iex"
if not exist "%UV%" goto fail
if not exist .venv\Scripts\python.exe "%UV%" venv --python 3.13 --managed-python .venv || goto fail
if not exist .venv-voice\Scripts\python.exe "%UV%" venv --python 3.11 --managed-python .venv-voice || goto fail
if not exist .venv-swar\Scripts\python.exe "%UV%" venv --python 3.13 --managed-python .venv-swar || goto fail
echo.
echo 2 of 4: software
"%UV%" pip install --python .venv\Scripts\python.exe -r requirements.txt || goto fail
"%UV%" pip install --python .venv-voice\Scripts\python.exe -r requirements-windows-voice.txt || goto fail
"%UV%" pip install --no-deps --python .venv-swar\Scripts\python.exe -r requirements-swar.txt || goto fail
echo.
echo 3 of 4: ready-made voices and Nepali My voice (2.4 GB)
.venv\Scripts\python.exe download_models.py || goto fail
echo.
echo 4 of 4: English and Hindi My voice (3.1 GB)
.venv-voice\Scripts\python.exe clone_worker.py --download || goto fail
echo.
echo Checking that it works
.venv\Scripts\python.exe smoke_test.py || goto fail
echo.
echo Voice Over is ready. Double-click start.bat to open it.
if not defined CI pause
exit /b 0
:vcredist
echo This PC is missing a free Microsoft component. Install it from this address, then run setup.bat again:
echo https://aka.ms/vs/17/release/vc_redist.x64.exe
:fail
echo.
echo Setup stopped. Read the message above, then run setup.bat again.
if not defined CI pause
exit /b 1
