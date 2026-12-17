@echo off
setlocal
set "PROJECT_DIR=%~dp0"

if not exist "%PROJECT_DIR%.venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    python -m venv "%PROJECT_DIR%.venv"
    if errorlevel 1 exit /b 1
    echo Installing CPU PyTorch...
    "%PROJECT_DIR%.venv\Scripts\python.exe" -m pip install torch --index-url https://download.pytorch.org/whl/cpu
    if errorlevel 1 exit /b 1
    echo Installing Python dependencies...
    "%PROJECT_DIR%.venv\Scripts\python.exe" -m pip install -r "%PROJECT_DIR%requirements.txt"
    if errorlevel 1 exit /b 1
)

if not exist "%PROJECT_DIR%.env" (
    if exist "%PROJECT_DIR%.env.example" (
        copy "%PROJECT_DIR%.env.example" "%PROJECT_DIR%.env" >nul
        echo Created .env from .env.example. Add OPENROUTER_API_KEY or GROQ_API_KEY in .env or Settings.
    )
)

echo Starting Adaptive AI Tutor (Streamlit)...
"%PROJECT_DIR%.venv\Scripts\python.exe" -m streamlit run "%PROJECT_DIR%app.py" --server.address 127.0.0.1 --server.port 8501
