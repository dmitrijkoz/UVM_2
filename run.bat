@echo off
setlocal

cd /d "%~dp0"
if not exist build mkdir build

echo Running Variant 10 assembler - Stage 2...
echo.
py -3 -m src.main examples\variant10_tests.asm -o build\variant10.bin --test
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
    echo Program finished successfully.
) else (
    echo Program finished with error code %EXIT_CODE%.
)

echo.
pause
exit /b %EXIT_CODE%
