@echo off
echo --- DIAGNOSING ELASTICSEARCH ---
echo Path: C:\elasticsearch-9.2.3\bin\elasticsearch.bat
echo.

set ES_PATH=C:\elasticsearch-9.2.3\bin\elasticsearch.bat

if exist "%ES_PATH%" (
    echo Found it! Attempting to start...
    echo (Checking for Java errors now...)
    echo.
    call "%ES_PATH%"
) else (
    echo ERROR: Could not find elasticsearch.bat at %ES_PATH%
    echo Please tell me where you installed it.
)
pause
