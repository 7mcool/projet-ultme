@echo off
rem Rafraichissement Trading Central (Task Scheduler MT5_TC_Refresh).
rem Declencheurs : creneaux fixes lun-ven 02:50/07:50/12:50/16:50/21:50 + dim 21:50 (GMT+1)
rem + ouverture de session + deverrouillage (rattrapage si PC eteint/en veille au creneau).
rem Garde anti-doublon : saute si un fetch a REUSSI il y a moins de 2 h
rem (2026-07-14 : 3h -> 2h, demande utilisateur "TC plus souvent" ; le veilleur
rem tools\tc_watchdog.ps1 relance des que le marker a plus de 2 h, PC allume).
rem Mode headful obligatoire (TC_HEADLESS=0) : le headless ne capture jamais la session TC.
cd /d C:\Users\hp\Documents\PROJET_ULTME
if not exist logs mkdir logs
powershell -NoProfile -Command "exit [int]((Test-Path 'logs\tc_last_success.marker') -and ((Get-Item 'logs\tc_last_success.marker').LastWriteTime -gt (Get-Date).AddHours(-2)))"
if %errorlevel%==1 (
  echo [%date% %time%] skip: fetch deja reussi il y a moins de 2h >> logs\tc_fetch_task.log
  exit /b 0
)
set TC_HEADLESS=0
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
echo [%date% %time%] --- run tc_fetch_task >> logs\tc_fetch_task.log
python tools\tc_fetch_pw.py >> logs\tc_fetch_task.log 2>&1
set RC=%errorlevel%
echo [%date% %time%] exit=%RC% >> logs\tc_fetch_task.log
if "%RC%"=="0" echo.> logs\tc_last_success.marker
exit /b %RC%
