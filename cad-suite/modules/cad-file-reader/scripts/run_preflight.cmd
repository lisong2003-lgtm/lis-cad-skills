@echo off
chcp 65001 >nul 2>nul
rem cad-file-reader / Windows preflight subset (generated, do not edit)
setlocal
set "SCRIPT_DIR=%~dp0"
set "SKILL_DIR=%SCRIPT_DIR%.."
set "PYEXE="
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 set "PYEXE=py -3"
if not defined PYEXE (
  python -c "import sys" >nul 2>nul
  if not errorlevel 1 set "PYEXE=python"
)
if not defined PYEXE (
  python3 -c "import sys" >nul 2>nul
  if not errorlevel 1 set "PYEXE=python3"
)
if not defined PYEXE (
  echo [cad-file-reader] Python 3 not found in PATH. 1^>^&2
  echo [cad-file-reader] Install Python 3.9+ from https://www.python.org/downloads/windows/ 1^>^&2
  echo [cad-file-reader] and tick "Add python.exe to PATH", then re-run this .cmd. 1^>^&2
  exit /b 3
)
rem vendor bootstrap (same contract as run_cad.cmd)
if not "%CAD_AUTO_SETUP%"=="0" if exist "%SCRIPT_DIR%ensure_runtime.cmd" (
  call "%SCRIPT_DIR%ensure_runtime.cmd" --quiet
  if errorlevel 4 exit /b 4
  if errorlevel 1 exit /b 1
)
echo === 1/4 self test ===
rem The lite package does not ship scripts\tests, so discover would always fail.
if exist "%SKILL_DIR%\scripts\tests" (
  %PYEXE% -m unittest discover -s "%SKILL_DIR%\scripts\tests" -p "test_*.py"
  if errorlevel 1 (
    echo [run_preflight] unittest failed. 1^>^&2
    exit /b 1
  )
) else (
  echo [run_preflight] scripts\tests not shipped, fall back to self_test.py
  %PYEXE% "%SKILL_DIR%\scripts\self_test.py" --out-dir "%TEMP%\cad-preflight"
  if errorlevel 1 (
    echo [run_preflight] self_test failed. 1^>^&2
    exit /b 1
  )
)
echo === 2/4 release scrub ===
%PYEXE% "%SKILL_DIR%\scripts\cad_release_scrub.py" "%SKILL_DIR%" --skip-dirs vendor,__pycache__,.git,node_modules,tests,outputs,examples
if errorlevel 1 (
  echo [run_preflight] scrub failed. 1^>^&2
  exit /b 1
)
echo === 3/4 skipped on Windows: SkillHub compliance scan ^& real-dwg regression ===
echo === 4/4 skipped on Windows: real-dwg regression needs a manifest and real drawings ===
echo [run_preflight] run those on macOS/CI before publishing.
echo Preflight done, Windows subset.
exit /b 0