@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"

if not exist "pubspec.yaml" goto missing_project
where flutter >nul 2>&1
if errorlevel 1 goto missing_flutter

set "DAKSORA_DEVICE=%~1"
if not defined DAKSORA_DEVICE set "DAKSORA_DEVICE=chrome"
set "DAKSORA_API=%~2"
if defined DAKSORA_API goto dependencies
if /I "%DAKSORA_DEVICE%"=="chrome" set "DAKSORA_API=http://127.0.0.1:8000"
if /I "%DAKSORA_DEVICE%"=="edge" set "DAKSORA_API=http://127.0.0.1:8000"
if /I "%DAKSORA_DEVICE%"=="windows" set "DAKSORA_API=http://127.0.0.1:8000"
if not defined DAKSORA_API goto missing_api

:dependencies
echo Keep the Daksora Django server running in another terminal.
echo Resolving Flutter dependencies...
call flutter pub get
if errorlevel 1 goto dependency_error
if /I "%DAKSORA_DEVICE%"=="chrome" goto browser
if /I "%DAKSORA_DEVICE%"=="edge" goto browser
call flutter run -d "%DAKSORA_DEVICE%" "--dart-define=API_BASE_URL=%DAKSORA_API%"
exit /b %errorlevel%

:browser
call flutter run -d "%DAKSORA_DEVICE%" --web-port 5000 "--dart-define=API_BASE_URL=%DAKSORA_API%"
exit /b %errorlevel%

:missing_project
echo ERROR: Run this script from the complete daksora_app folder.
exit /b 1

:missing_flutter
echo ERROR: Flutter is not on PATH. Install Flutter stable 3.44 or newer.
echo Follow https://docs.flutter.dev/install then reopen CMD or VS Code.
exit /b 1

:missing_api
echo ERROR: Supply the Django server address as the second argument.
echo Emulator example: Start-Daksora-App.cmd emulator-5554 http://10.0.2.2:8000
echo For a phone, use the device ID from flutter devices and your PC's Wi-Fi IPv4 address.
exit /b 2

:dependency_error
echo Dependency setup failed. Read the first error above, then run flutter doctor -v.
echo This project requires Flutter 3.44 or newer. No app has been started.
exit /b 1
