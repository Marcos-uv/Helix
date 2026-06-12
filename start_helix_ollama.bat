@echo off
title HELIX + OLLAMA

color 0A

echo =====================================
echo      HELIX + OLLAMA BOOT
echo =====================================

cd /d D:\Helix

echo [1/4] Iniciando Ollama...
start "Ollama Server" cmd /k ollama serve

echo [2/4] Ativando ambiente virtual...
call .venv\Scripts\activate

echo [3/4] Iniciando backend...
start "Helix Backend" cmd /k uvicorn backend.main:app --reload

echo [4/4] Abrindo interface...
timeout /t 5 >nul
start "" http://127.0.0.1:8000/app

echo.
echo =====================================
echo Helix + Ollama ONLINE
echo =====================================
pause