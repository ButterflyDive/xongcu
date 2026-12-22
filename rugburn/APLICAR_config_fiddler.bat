@echo off
title Aplicar config rugburn (updatelist local)
:: --- auto-elevacao (pede admin) ---
net session >nul 2>&1
if %errorlevel% neq 0 (
  echo Pedindo permissao de administrador...
  powershell -Command "Start-Process '%~f0' -Verb RunAs"
  exit /b
)

set "GAME=C:\Program Files (x86)\NtreevSoft\PangYa"
set "RUG=%~dp0"

echo Aplicando config com redirecionamento do updatelist...
echo.

:: backup da config atual (sem sobrescrever um backup bom)
if exist "%GAME%\rugburn.json" (
  copy /Y "%GAME%\rugburn.json" "%GAME%\rugburn.json.prev" >nul
  echo [OK] Config anterior salva em rugburn.json.prev
)

copy /Y "%RUG%rugburn.fiddler.json" "%GAME%\rugburn.json" >nul
if errorlevel 1 (echo [ERRO] Falha ao gravar.) else (echo [OK] rugburn.json aplicado.)

echo.
echo === Config nova: ===
type "%GAME%\rugburn.json"
echo.
echo ============================================================
echo  ORDEM PARA JOGAR:
echo   1) Rode INICIAR_servidor_updatelist.bat (deixe aberto)
echo   2) Abra o ProjectG.exe
echo ============================================================
echo.
pause
