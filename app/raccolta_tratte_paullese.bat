@echo off
REM Creato il: 2026-11-18 18:20
REM Raccolta Paullese Monitor: lancia il collector e scrive l esito in un log.
cd /d D:\GitHub\paullese-monitor
echo [%date% %time%] avvio >> D:\GitHub\raccolta_paullese.log
C:\Users\ACER\anaconda3\python.exe -m app.collector >> D:\GitHub\raccolta_paullese.log 2>&1
echo [%date% %time%] fine, codice %errorlevel% >> D:\GitHub\raccolta_paullese.log