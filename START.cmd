@echo off
cd /d "%~dp0"
:menu
echo.
echo TEA DATA LAB - choose a step
echo 1 Generate synthetic CSV files
echo 2 Load baseline and build tables
echo 3 Inspect warehouse and orders
echo 4 Apply late corrections
echo 5 Replay corrections and verify
echo 6 Simulate a failure and check rollback
echo 7 Run all automated checks in isolation
echo 8 SQL practice console
echo 9 Exit
choice /c 123456789
set step=%errorlevel%
if "%step%"=="9" exit /b
call run.cmd %step%
pause
goto menu
