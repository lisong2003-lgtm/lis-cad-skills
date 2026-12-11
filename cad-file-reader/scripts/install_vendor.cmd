@echo off
chcp 65001 >nul 2>nul
rem cad-file-reader / Windows: bundle vendor deps with pip (generated, do not edit)
setlocal
set "SCRIPT_DIR=%~dp0"
set "PYEXE="
python -c "import sys" >nul 2>nul
if not errorlevel 1 set "PYEXE=python"
if not defined PYEXE (
  py -3 -c "import sys" >nul 2>nul
  if not errorlevel 1 set "PYEXE=py -3"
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
set "VENDOR=%SCRIPT_DIR%..\vendor"
rem Readiness must check this platform's native extension _core*.pyd.
rem A macOS bundle ships _core.abi3.so; checking ezdxf\__init__.py alone would
rem treat that bundle as installed and fail later with "DLL load failed".
set "VENDOR_OK="
if exist "%VENDOR%\ezdxf\__init__.py" if exist "%VENDOR%\fontTools" (
  for %%F in ("%VENDOR%\ezdwg\*_core*.pyd") do if exist "%%~fF" set "VENDOR_OK=1"
)
if "%CAD_FORCE_INSTALL%"=="1" set "VENDOR_OK="
if defined VENDOR_OK (
  echo [install_vendor] vendor already present, nothing to do.
  echo [install_vendor] force reinstall: set CAD_FORCE_INSTALL=1
  exit /b 0
)
echo [install_vendor] installing ezdwg / ezdxf / fonttools / pyparsing / numpy / typing_extensions ...
%PYEXE% -m pip install --disable-pip-version-check --no-input --target "%VENDOR%" "ezdwg==0.17.3" "ezdxf==1.4.4" fonttools pyparsing numpy typing_extensions
if errorlevel 1 (
  echo [install_vendor] pip failed. Check network / 64-bit Python 3.9+ / pip upgrade. 1^>^&2
  exit /b 1
)
rem Windows only loads .pyd; drop the _core*.so copied from a macOS bundle
del /q "%VENDOR%\ezdwg\*_core*.so" >nul 2>nul
set "VENDOR_OK="
for %%F in ("%VENDOR%\ezdwg\*_core*.pyd") do if exist "%%~fF" set "VENDOR_OK=1"
if not defined VENDOR_OK (
  echo [install_vendor] ezdwg native extension (.pyd) still missing after install. 1^>^&2
  echo [install_vendor] Need 64-bit Python 3.9+ and pip >= 21; try upgrading pip. 1^>^&2
  exit /b 1
)
echo [install_vendor] done. Verify with: scripts\deps_check.cmd
exit /b 0