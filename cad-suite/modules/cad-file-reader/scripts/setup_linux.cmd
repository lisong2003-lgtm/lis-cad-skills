@echo off
chcp 65001 >nul 2>nul
rem cad-file-reader / setup_linux is Linux-only (generated, do not edit)
echo [cad-file-reader] setup_linux.sh targets Linux (apt/dnf). It does nothing useful on Windows. 1^>^&2
echo [cad-file-reader] On Windows use: 1^>^&2
echo     powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 1^>^&2
echo [cad-file-reader] Or just install vendor:  scripts\install_vendor.cmd 1^>^&2
exit /b 2