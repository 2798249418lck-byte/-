@echo off
echo Installing WSL2 for Docker Desktop...
echo This is for Big Data Experiment - Student 2311351103
dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart
echo WSL features enabled. Please restart your computer.
pause
