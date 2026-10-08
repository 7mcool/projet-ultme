@echo off
rem Rafraichissement Trading Central (Task Scheduler MT5_TC_Refresh).
rem Declencheurs 2026-07-20 : cadence HORAIRE (repetition toutes les 60 min sur 24 h)
rem + ouverture de session + deverrouillage (rattrapage si PC eteint/en veille au creneau).
rem   Commande a passer UNE fois en admin sur le PC :
rem     schtasks /Change /TN "MT5_TC_Refresh" /RI 60 /DU 24:00
rem Garde anti-doublon : saute si un fetch a REUSSI il y a moins de 50 MINUTES.
rem Exception explicite : l'argument "force" vient du bouton Telegram via tc_watchdog.ps1.
rem Une demande manuelle de rafraichissement doit faire une vraie collecte, pas un faux succes "skip".
rem (2026-07-14 : 3h -> 2h ; 2026-07-20 : 2h -> 50 min, choix utilisateur "TC chaque heure".
rem  50 < 60 volontairement : sinon la garde annulerait une execution horaire sur deux.
rem  Le veilleur tools\tc_watchdog.ps1 relance des que le marker a plus de 1 h, PC allume,
rem  et immediatement sur demande via le drapeau TC_REFRESH.flag du VPS.)
rem Mode headful obligatoire (TC_HEADLESS=0) : le headless ne capture jamais la session TC.
cd /d C:\Users\hp\Documents\PROJET_ULTME
if not exist logs mkdir logs
if /I not "%~1"=="force" (
  powershell -NoProfile -Command "exit [int]((Test-Path 'logs\tc_last_success.marker') -and ((Get-Item 'logs\tc_last_success.marker').LastWriteTime -gt (Get-Date).AddMinutes(-50)))"
  if errorlevel 1 (
    echo [%date% %time%] skip: fetch deja reussi il y a moins de 50 min >> logs\tc_fetch_task.log
    exit /b 0
  )
)
set TC_HEADLESS=0
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
echo [%date% %time%] --- run tc_fetch_task mode=%~1 >> logs\tc_fetch_task.log
python tools\tc_fetch_pw.py >> logs\tc_fetch_task.log 2>&1
set RC=%errorlevel%
echo [%date% %time%] exit=%RC% >> logs\tc_fetch_task.log
if "%RC%"=="0" echo.> logs\tc_last_success.marker
exit /b %RC%
