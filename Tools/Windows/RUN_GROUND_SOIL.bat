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

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $scriptPath=$env:GG_SCRIPT; $tmpPath=$env:GG_TEMP_SCRIPT; $jsonPath=Join-Path $env:TEMP 'GroundGrassland_github_response.json'; $url='https://api.github.com/repos/m73477656-spec/game-3d-assets./contents/Tools/Blender/generate_ground_soil.py?ref=main'; try { $curl=Get-Command curl.exe -ErrorAction SilentlyContinue; if(-not $curl){throw 'curl.exe was not found on this Windows installation.'}; $status=& curl.exe --location --silent --show-error --connect-timeout 12 --max-time 40 -H 'User-Agent: GroundGrasslandLauncher' -H 'Accept: application/vnd.github+json' -w '%{http_code}' -o $jsonPath $url; $curlExit=$LASTEXITCODE; if($curlExit -ne 0 -or -not $status -or $status -eq '000'){ if(Test-Path -LiteralPath $scriptPath){Write-Output ('GitHub connection failed; using the last saved generator. curl exit code: ' + $curlExit); exit 0}; throw ('Could not reach GitHub. curl exit code: ' + $curlExit) }; if([string]$status -eq '404'){throw 'GitHub returned HTTP 404. Refusing to run an old cached generator.'}; if([string]$status -ne '200'){ if(Test-Path -LiteralPath $scriptPath){Write-Output ('GitHub HTTP ' + $status + '; using the last saved generator.'); exit 0}; throw ('GitHub returned HTTP ' + $status) }; $r=Get-Content -LiteralPath $jsonPath -Raw | ConvertFrom-Json; if(-not $r.content){throw 'GitHub returned an empty generator.'}; $bytes=[Convert]::FromBase64String(($r.content -replace '\s','')); [IO.File]::WriteAllBytes($tmpPath,$bytes); if((Get-Item -LiteralPath $tmpPath).Length -lt 10000){throw 'Downloaded generator is unexpectedly small.'}; $versionLine=(Select-String -LiteralPath $tmpPath -Pattern '^VERSION = ' | Select-Object -First 1).Line; if(-not $versionLine){throw 'Generator version marker was not found.'}; Move-Item -LiteralPath $tmpPath -Destination $scriptPath -Force; Write-Output ('Latest generator downloaded: ' + $versionLine.Trim()); exit 0 } catch { if(Test-Path -LiteralPath $tmpPath){Remove-Item -LiteralPath $tmpPath -Force -ErrorAction SilentlyContinue}; Write-Output ('UPDATE ERROR: ' + $_.Exception.Message); exit 1 }"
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
