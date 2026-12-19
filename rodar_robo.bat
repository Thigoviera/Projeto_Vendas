@echo off
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
title Robo de Ofertas - feche esta janela para parar
set PY=python
where python >nul 2>&1 || set PY=py
echo Robo de ofertas rodando. Feche esta janela para parar. Log em robo_log.txt
%PY% -u main.py --robo 2>&1 | powershell -NoProfile -Command "$input | Tee-Object -FilePath robo_log.txt -Append"
pause
