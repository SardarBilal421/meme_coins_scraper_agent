@echo off
echo 🚀 Starting CONTINUOUS Multithreaded DexScreener System
echo 🔄 System will run continuously and append data to existing sheets
echo ⏰ Scraping every 30 seconds (much more frequent!)
echo 🛑 Press Ctrl+C to stop
echo.
cd /d "E:\Web Scrapping"
"C:\Users\bilal\AppData\Local\Programs\Python\Python310\python.exe" multithreaded_dexscreener_system.py
pause 