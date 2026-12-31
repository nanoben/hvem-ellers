@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0spil"
where py >nul 2>nul && (py -3 server.py --aabn & goto slut)
where python >nul 2>nul && (python server.py --aabn & goto slut)
echo Spillet mangler Python 3. Hent det gratis paa https://www.python.org/downloads/
echo Saet flueben ved "Add python.exe to PATH", naar du installerer, og proev igen.
:slut
pause
