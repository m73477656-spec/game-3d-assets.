@echo off
setlocal EnableExtensions
title Ground Grassland - Auto Updating Launcher

rem Stable launcher: download the latest generator from GitHub on each run.
set "CACHE=%LOCALAPPDATA%\GroundGrassland"
set "SCRIPT=%CACHE%\generate_ground_soil.py"
set "TEMP_SCRIPT=%CACHE%\generate_ground_soil.py.download"
set "OUTPUT=%USERPROFILE%\Documents\GroundGrassland\Materials-Textures\Ground_Grassland"
set "BLENDER_EXE="
set "GG_SCRIPT=%SCRIPT%"
set "GG_TEMP_SCRIPT=%TEMP_SCRIPT%"

echo ============================================
echo      GROUND GRASSLAND - AUTO UPDATE
echo ============================================
echo.
echo Checking GitHub for the latest generator...
echo If internet is unavailable, the last saved generator will be used.
echo.
if not exist "%CACHE%" mkdir "%CACHE%"
if not exist "%OUTPUT%" mkdir "%OUTPUT%"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $scriptPath=$env:GG_SCRIPT; $tmpPath=$env:GG_TEMP_SCRIPT; try { $null=Get-Command curl.exe -ErrorAction Stop; $cache=[guid]::NewGuid().ToString('N'); $urls=@('https://raw.githubusercontent.com/m73477656-spec/game-3d-assets./main/Tools/Blender/generate_ground_soil.py?cache='+$cache, 'https://raw.githubusercontent.com/m73477656-spec/game-3d-assets'+[char]37+'2E/main/Tools/Blender/generate_ground_soil.py?cache='+$cache); $downloaded=$false; $lastStatus='000'; foreach($url in $urls){ $lastStatus=& curl.exe --location --silent --show-error --connect-timeout 12 --max-time 45 -H 'User-Agent: GroundGrasslandLauncher' -H 'Cache-Control: no-cache' -w ([string][char]37+'{http_code}') -o $tmpPath $url; $curlExit=$LASTEXITCODE; if($curlExit -eq 0 -and [string]$lastStatus -eq '200' -and (Test-Path -LiteralPath $tmpPath)){ $downloaded=$true; break }; if([string]$lastStatus -eq '404'){ continue }; if($curlExit -ne 0 -or [string]$lastStatus -eq '000'){ break } }; if(-not $downloaded){ if([string]$lastStatus -eq '404'){ Write-Output 'UPDATE ERROR: GitHub returned 404 for both raw-file URL forms. No cached version will be run.'; exit 1 }; if(Test-Path -LiteralPath $scriptPath){ Write-Output ('GitHub connection failed (HTTP ' + $lastStatus + '); using the last saved generator.'); exit 0 }; throw ('Could not download the generator (HTTP ' + $lastStatus + ') and no saved copy exists.') }; $source=[IO.File]::ReadAllText($tmpPath); $match=[regex]::Match($source,'(?m)^VERSION = "([0-9]+\.[0-9]+\.[0-9]+)"$'); if(-not $match.Success -or $source -notmatch 'def build_fields\(size, seed\)' -or $source -notmatch 'def main\(\)'){ throw 'Downloaded file failed generator validation; cached copy was not overwritten.' }; Move-Item -LiteralPath $tmpPath -Destination $scriptPath -Force; Write-Output ('Latest generator downloaded: VERSION = ' + $match.Groups[1].Value); exit 0 } catch { if(Test-Path -LiteralPath $tmpPath){Remove-Item -LiteralPath $tmpPath -Force -ErrorAction SilentlyContinue}; Write-Output ('UPDATE ERROR: ' + $_.Exception.Message); exit 1 }"
if errorlevel 1 goto finish_error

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
echo Creating the grassland material now.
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
echo ============================================
if exist "%OUTPUT%\Preview\index.html" start "" "%OUTPUT%\Preview\index.html"
echo.
pause
goto :EOF

:missing_blender
echo.
echo ERROR: Blender was not found.
goto finish_error

:finish_error
echo.
echo Generation did not finish successfully.
echo Check the messages above.
echo.
pause
exit /b 1
