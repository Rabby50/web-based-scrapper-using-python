@echo off
cd /d %~dp0
echo ============================================================
echo  Playwright Studio - Page Inspector (no DevTools needed)
echo ============================================================
echo.
set /p URL=Paste your website link here, then press Enter:
if "%URL%"=="" (
  echo No link entered. Exiting.
  pause
  exit /b
)
echo.
set /p SEL=Optional: selectors to count, comma separated ^(or just press Enter for none^):
echo.
if "%SEL%"=="" (
  .venv\Scripts\python.exe inspect_page.py "%URL%" --save
) else (
  .venv\Scripts\python.exe inspect_page.py "%URL%" --selectors "%SEL%" --save
)
echo.
echo Done. Saved files: data\inspect\page.html  and  data\inspect\page.aria.txt
echo Open them in VS Code and press Ctrl+F to search class names / text.
pause
