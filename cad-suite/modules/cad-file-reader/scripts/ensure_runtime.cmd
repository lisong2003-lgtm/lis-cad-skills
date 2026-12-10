@echo off
chcp 65001 >nul 2>nul
rem cad-file-reader / Windows: ensure vendor is present (generated, do not edit)
setlocal
set "SCRIPT_DIR=%~dp0"
set "VENDOR=%SCRIPT_DIR%..\vendor"
set "VENDOR_OK="
if exist "%VENDOR%\ezdxf\__init__.py" if exist "%VENDOR%\fontTools" (
  for %%F in ("%VENDOR%\ezdwg\*_core*.pyd") do if exist "%%~fF" set "VENDOR_OK=1"
)
if defined VENDOR_OK exit /b 0
if "%CAD_AUTO_SETUP%"=="0" (
  echo [ensure_runtime] vendor missing and CAD_AUTO_SETUP=0. Run: scripts\install_vendor.cmd 1^>^&2
  exit /b 4
)
echo [ensure_runtime] vendor missing (or lacks this platform's .pyd), installing ...
call "%SCRIPT_DIR%install_vendor.cmd"
exit /b %ERRORLEVEL%