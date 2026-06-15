@echo off
title BigData Lab Setup - 2311351103

echo ==========================================
echo   BigData Lab - Admin Setup
echo   Student: 2311351103 Liu Chengkang
echo ==========================================
echo.
echo Step 1/3: Enable WSL feature...
dism /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
echo Step 1 done.
echo.
echo Step 2/3: Enable VirtualMachinePlatform...
dism /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart
echo Step 2 done.
echo.
echo Step 3/3: Install WSL2 kernel update...
if exist "%TEMP%\wsl_update_x64.msi" goto install_msi
echo Downloading WSL2 kernel from Microsoft CDN...
curl -L -o "%TEMP%\wsl_update_x64.msi" "https://wslstorestorage.blob.core.windows.net/wslblob/wsl_update_x64.msi"
:install_msi
if exist "%TEMP%\wsl_update_x64.msi" msiexec /i "%TEMP%\wsl_update_x64.msi" /quiet /norestart
echo Step 3 done.
echo.
echo ==========================================
echo   Setup complete! Please RESTART your PC.
echo   After restart, Docker Desktop will work.
echo   Student ID: 2311351103
echo ==========================================
pause
