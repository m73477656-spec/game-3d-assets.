@echo off
setlocal EnableExtensions
title Ground Grassland - Standalone Launcher

rem Standalone: this BAT can be placed anywhere and needs no other project files.
set "CACHE=%LOCALAPPDATA%\GroundGrassland"
set "WORK=%USERPROFILE%\Documents\GroundGrassland"
set "SCRIPT=%CACHE%\generate_ground_soil.py"
set "TEMP_SCRIPT=%CACHE%\generate_ground_soil.py.download"
set "OUTPUT=%WORK%\Materials-Textures\Ground_Grassland"
set "ZIP=%TEMP%\ground-grassland-latest.zip"
set "EXTRACT=%TEMP%\ground-grassland-extract"
set "ARCHIVE_URL=https://github.com/m73477656-spec/game-3d-assets./archive/refs/heads/main.zip"
set "BLENDER_EXE="

echo ============================================
echo      GROUND GRASSLAND - STANDALONE
echo ============================================
echo.
echo This launcher works by itself.
echo Generator cache:
echo "%CACHE%"
echo Generated files:
echo "%OUTPUT%"
echo.

if not exist "%CACHE%" mkdir "%CACHE%"
if not exist "%WORK%" mkdir "%WORK%"

echo Downloading the latest project archive from GitHub...
if exist "%ZIP%" del "%ZIP%"
if exist "%EXTRACT%" rmdir /s /q "%EXTRACT%"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; try { [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%ARCHIVE_URL%' -OutFile '%ZIP%' -UseBasicParsing; Expand-Archive -LiteralPath '%ZIP%' -DestinationPath '%EXTRACT%' -Force; $src=Get-ChildItem -LiteralPath '%EXTRACT%' -Filter 'generate_ground_soil.py' -Recurse | Select-Object -First 1; if ($null -eq $src) { throw 'Generator script was not found inside the GitHub archive.' }; Copy-Item -LiteralPath $src.FullName -Destination '%TEMP_SCRIPT%' -Force; if ((Get-Item '%TEMP_SCRIPT%').Length -lt 10000) { throw 'Downloaded generator is unexpectedly small.' }; Move-Item -Force '%TEMP_SCRIPT%' '%SCRIPT%'; exit 0 } catch { Write-Output $_.Exception.Message; exit 1 } finally { Remove-Item '%ZIP%' -Force -ErrorAction SilentlyContinue; Remove-Item '%EXTRACT%' -Recurse -Force -ErrorAction SilentlyContinue }"

if errorlevel 1 (
  echo.
  if exist "%SCRIPT%" (
    echo WARNING: GitHub download failed. Using the last saved generator.
  ) else (
    echo ERROR: Download failed and there is no cached generator.
    echo Check your internet connection and try again.
    goto finish_error
  )
) else (
  echo Latest generator downloaded and saved.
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
echo Generating the grassland material now.
echo Do not close Blender until generation completes.
echo.

if exist "%OUTPUT%\GENERATION_OK.txt" del "%OUTPUT%\GENERATION_OK.txt"
if exist "%OUTPUT%\GENERATION_FAILED.txt" del "%OUTPUT%\GENERATION_FAILED.txt"

"%BLENDER_EXE%" --factory-startup --python "%SCRIPT%" -- --output "%OUTPUT%" --resolution 2048 --no-open-preview
set "RC=%ERRORLEVEL%"

if not "%RC%"=="0" (
  echo.
  echo Blender exited with error code %RC%.
  goto finish_error
)

if not exist "%OUTPUT%\GENERATION_OK.txt" (
  echo.
  echo ERROR: Blender did not create its success marker.
  if exist "%OUTPUT%\GENERATION_FAILED.txt" type "%OUTPUT%\GENERATION_FAILED.txt"
  goto finish_error
)

echo.
echo ============================================
echo GENERATION FINISHED
echo.
echo Preview:
echo "%OUTPUT%\Preview\index.html"
echo.
echo Generated files:
echo "%OUTPUT%"
echo ============================================
echo Opening the preview in your browser...
if exist "%OUTPUT%\Preview\index.html" start "" "%OUTPUT%\Preview\index.html"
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
