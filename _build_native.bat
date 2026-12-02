@echo off
REM Product inputs for the shared MinGW quick build.
python "%~dp0segagenesisrecomp\tools\build_title.py" --title "%~dp0." --rom "%~dp0game\rka.bin" --prefix rka --target RKARecomp --build-dir "%~dp0build" --profile quick
exit /b %errorlevel%
