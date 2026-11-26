@echo off
chcp 65001 >nul
title KIMIA - Serveur de démonstration
python --version >nul 2>&1
if errorlevel 1 (
  echo Python n'est pas installe ou n'est pas dans le PATH.
  pause
  exit /b 1
)
python serveur.py
pause
