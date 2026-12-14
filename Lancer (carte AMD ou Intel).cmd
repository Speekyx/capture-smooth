@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Capture Smooth - carte AMD / DirectML
python --version >nul 2>&1 || (echo Python est introuvable. Installe-le depuis python.org en cochant "Add python.exe to PATH", puis relance ce fichier. & start https://www.python.org/downloads/ & pause & exit /b 1)
python -c "import onnxruntime, glfw, OpenGL, cv2, qtpy, comtypes, sounddevice, windows_capture" >nul 2>&1 || (echo Installation des modules, une seule fois, quelques minutes... & python -m pip install numpy opencv-python-headless glfw PyOpenGL sounddevice comtypes windows-capture pyside6-essentials qtpy onnxruntime-directml || (echo Installation impossible. & pause & exit /b 1))
echo.
echo Cartes graphiques vues par DirectML :
python gpus.py
echo.
python smooth.py %*
pause
