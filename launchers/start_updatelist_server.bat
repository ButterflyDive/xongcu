@echo off
REM Inicia o servidor local do updatelist (substituto do Fiddler).
REM DEIXE esta janela ABERTA enquanto joga. Ctrl+C ou feche para parar.
title PangYa Updatelist Server - NAO FECHE
cd /d "%~dp0\..\tools"
echo ============================================================
echo  Servindo updatelist_patched.bin em http://127.0.0.1:8090
echo  Deixe esta janela ABERTA enquanto joga.
echo ============================================================
echo.
python updatelist_server.py updatelist_patched.bin 8090
pause
