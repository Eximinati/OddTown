@echo off
setlocal
set CLIP=%~1
set MODE=%~2
if "%CLIP%"=="" set CLIP=blackboard_10s
if "%MODE%"=="" set MODE=preview
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0host_render.ps1" -Clip "%CLIP%" -Mode "%MODE%" %3 %4
pause
