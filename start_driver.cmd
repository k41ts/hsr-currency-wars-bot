@echo off
powershell -NoProfile -Command "Start-Process python -Verb RunAs -ArgumentList ('\"' + '%~dp0driver.py' + '\"')"
