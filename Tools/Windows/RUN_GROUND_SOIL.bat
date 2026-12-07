@echo off
setlocal
set "ROOT=%~dp0..\.."
set "BLENDER_EXE=blender"

if /I "%BLENDER_EXE%"=="blender" (
  where blender >nul 2>nul
  if errorlevel 1 goto missing_blender
) else (
  if not exist "%BLENDER_EXE%" goto missing_blender
)

"%BLENDER_EXE%" --background --factory-startup --python "%ROOT%\Tools\Blender\generate_ground_soil.py" -- --output "%ROOT%\Materials-Textures\Ground_Soil" --resolution 2048
if errorlevel 1 (
  echo.
  echo Ground Soil generation failed. Read the Blender error above.
  pause
  exit /b 1
)
echo.
echo Ground Soil generated. Review Materials-Textures\Ground_Soil\Preview\Soil_Tile_3x3.png
pause
endlocal
exit /b 0

:missing_blender
echo Blender was not found.
echo Set BLENDER_EXE near the top of this BAT file to the full path of blender.exe.
echo Example: set "BLENDER_EXE=C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"
pause
exit /b 1
