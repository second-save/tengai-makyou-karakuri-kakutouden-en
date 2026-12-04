@echo off
rem Usage: apply.bat "C:\path\to\folder with the original .cue and .bin files"
rem Put xdelta3.exe (https://github.com/jmacd/xdelta-gpl/releases) next to this file, or use Delta Patcher.
setlocal
set "SRC=%~1"
if "%SRC%"=="" (echo usage: apply.bat "C:\path\to\original\folder" & exit /b 1)
set "HERE=%~dp0"
set "NAME=Tengai Makyou - Dennou Karakuri Kakutouden (Japan)"
set "OUT=%HERE%Tengai Makyou - Dennou Karakuri Kakutouden (English)"
if not exist "%OUT%" mkdir "%OUT%"
copy /y "%SRC%\%NAME%.cue" "%OUT%\" >nul || exit /b 1
copy /y "%SRC%\%NAME% (Track 01).bin" "%OUT%\" >nul || exit /b 1
for %%n in (02 03 04 05 06 07 08 09 10 11 12 13) do (
  echo Patching track %%n
  "%HERE%xdelta3.exe" -d -f -s "%SRC%\%NAME% (Track %%n).bin" "%HERE%patches\Track %%n.xdelta" "%OUT%\%NAME% (Track %%n).bin" || exit /b 1
)
echo Done: %OUT%
