@echo off
setlocal EnableExtensions
title Ground Grassland - Blender Generator
set "ROOT=%~dp0..\.."
set "SCRIPT=%ROOT%\Tools\Blender\generate_ground_soil.py"
set "OUTPUT=%ROOT%\Materials-Textures\Ground_Grassland"
set "BLENDER_EXE="

echo ============================================
echo          GROUND GRASSLAND TEXTURE GENERATOR
echo ============================================
echo.
echo Checking files...

if not exist "%SCRIPT%" (
  echo ERROR: Python script not found:
  echo "%SCRIPT%"
  echo.
  echo Make sure you extracted the FULL ZIP archive first.
  goto finish_error
)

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
echo The Blender application window should open now.
echo Do not close Blender while the material is being generated.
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
  echo ERROR: Blender ended without a success marker. The script likely failed.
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
echo Your browser should open the new local preview automatically.
echo Preview page: "%OUTPUT%\Preview\index.html"
echo Ground tile image: "%OUTPUT%\Preview\Ground_Grassland_Tile_3x3.png"
if exist "%OUTPUT%\Godot\Ground_Grassland.glb" echo Godot model: "%OUTPUT%\Godot\Ground_Grassland.glb"
if not exist "%OUTPUT%\Godot\Ground_Grassland.glb" echo GLB export status: "%OUTPUT%\Godot\GLB_EXPORT_STATUS.txt"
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
