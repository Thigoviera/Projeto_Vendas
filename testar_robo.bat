@echo off
cd /d "%~dp0"
echo Rodando diagnostico... (log em diagnostico_log.txt)
set PY=python
where python >nul 2>&1 || set PY=py
> diagnostico_log.txt (
  echo === %date% %time% ===
  %PY% --version
  %PY% -m pip install -q -r requirements.txt
  %PY% scripts\diagnostico.py
) 2>&1
type diagnostico_log.txt
echo.
echo Pronto. Pode fechar esta janela.
pause
