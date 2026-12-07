@echo off
setlocal EnableExtensions
title Ground Grassland - Auto Updating Blender Generator

set "ROOT=%~dp0..\.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
set "SCRIPT=%ROOT%\Tools\Blender\generate_ground_soil.py"
set "OUTPUT=%ROOT%\Materials-Textures\Ground_Grassland"
set "TEMP_SCRIPT=%SCRIPT%.download"
set "REMOTE_SCRIPT_URL=https://raw.githubusercontent.com/m73477656-spec/game-3d-assets./main/Tools/Blender/generate_ground_soil.py"
set "BLENDER_EXE="

echo ============================================
echo      GROUND GRASSLAND - AUTO UPDATE
echo ============================================
echo.
echo Checking for the latest generator on GitHub...

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; try { Invoke-WebRequest -Uri '%REMOTE_SCRIPT_URL%' -OutFile '%TEMP_SCRIPT%' -UseBasicParsing; if ((Get-Item '%TEMP_SCRIPT%').Length -lt 10000) { throw 'Downloaded generator is unexpectedly small.' }; Move-Item -Force '%TEMP_SCRIPT%' '%SCRIPT%'; exit 0 } catch { if (Test-Path '%TEMP_SCRIPT%') { Remove-Item '%TEMP_SCRIPT%' -Force }; exit 1 }"

if errorlevel 1 (
  echo.
  if exist "%SCRIPT%" (
    echo WARNING: Could not reach GitHub. Using the last downloaded generator.
  ) else (
    echo ERROR: Could not download the generator and no local copy exists.
    echo Check your internet connection and try again.
    goto finish_error
  )
) else (
  echo Latest generator downloaded successfully.
)

echo.
echo Looking for Blender...

for /f "delims=" %%B in ('where blender 2^>nul') do (
  set "BLENDER_EXE=%%B"
  goto blender_found
)

if defined ProgramFiles (
  for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender*") do (
    if exist "%%~fD\blender.exe" set "BLENDER_EXE=%%~fD\blender.exe"
  )
)
if defined BLENDER_EXE goto blender_found

if defined LOCALAPPDATA (
  for /d %%D in ("%LOCALAPPDATA%\Programs\Blender Foundation\Blender*") do (
    if exist "%%~fD\blender.exe" set "BLENDER_EXE=%%~fD\blender.exe"
  )
)
if defined BLENDER_EXE goto blender_found

echo Blender was not found automatically.
echo.
set /p "BLENDER_EXE=Paste the full path to blender.exe and press Enter: "
if not exist "%BLENDER_EXE%" goto missing_blender

:blender_found
echo Blender found:
echo "%BLENDER_EXE%"
echo.
echo Blender will open and generate the grassland material.
echo The local preview page should open in your browser when finished.
echo.

if exist "%OUTPUT%\GENERATION_OK.txt" del "%OUTPUT%\GENERATION_OK.txt"
if exist "%OUTPUT%\GENERATION_FAILED.txt" del "%OUTPUT%\GENERATION_FAILED.txt"

"%BLENDER_EXE%" --factory-startup --python "%SCRIPT%" -- --output "%OUTPUT%" --resolution 2048
set "RC=%ERRORLEVEL%"

if not "%RC%"=="0" (
  echo.
  echo Blender exited with error code %RC%.
  goto finish_error
)

if not exist "%OUTPUT%\GENERATION_OK.txt" (
  echo.
  echo ERROR: Blender ended without a success marker.
  if exist "%OUTPUT%\GENERATION_FAILED.txt" type "%OUTPUT%\GENERATION_FAILED.txt"
  goto finish_error
)

echo.
echo ============================================
echo GENERATION FINISHED
echo.
echo Result folder:
echo "%OUTPUT%"
echo.
echo Preview page:
echo "%OUTPUT%\Preview\index.html"
echo.
echo The latest generator will be downloaded automatically
echo from GitHub the next time you run this file.
echo ============================================
echo.
pause
exit /b 0

:missing_blender
echo.
echo ERROR: The path to blender.exe is invalid.
echo Install Blender 4.2 or newer, then run this file again.
goto finish_error

:finish_error
echo.
echo The generator did not finish. Please send a photo of this window.
echo.
pause
exit /b 1
