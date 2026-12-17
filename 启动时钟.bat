@echo off
set "PYW=%LOCALAPPDATA%\Programs\Python\Python38\pythonw.exe"
if not exist "%PYW%" set "PYW=pythonw"
start "" "%PYW%" "%~dp0clock_widget.pyw"
