@echo off
cd /d "C:\Users\adula\atlas"
start "" /B "C:\Users\adula\AppData\Local\Programs\Python\Python311\pythonw.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8001
start "" /B "C:\Users\adula\AppData\Local\Programs\Python\Python311\pythonw.exe" atlas_main.py
