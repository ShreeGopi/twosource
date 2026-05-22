@echo off
cd /d "%~dp0"
start "TWOSOURCE Backend" cmd /k run-backend.cmd
start "TWOSOURCE Frontend" cmd /k run-frontend.cmd
