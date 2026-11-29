@echo off
rem -------------------------------------------------
rem Voyage Analytics – Local launcher (Windows batch)
rem -------------------------------------------------

rem 1. Ensure virtual env exists
if not exist .venv (
    echo Creating virtual environment... && python -m venv .venv
)

rem 2. Activate virtual env
call .venv\Scripts\activate.bat

rem 3. Install requirements if needed
pip install --quiet --upgrade pip >NUL
pip install --quiet -r requirements.txt

rem 4. Create dummy model if missing
if not exist artifacts\flight_price_pipeline.joblib (
    echo Creating dummy model for development... && python scripts\run_local.py --create-dummy
)

rem 5. Start Flask API in a separate console window
start "Flask API" cmd /k "call .venv\Scripts\activate.bat && python scripts\run_local.py"

rem 6. Give API a moment to start
ping -n 5 127.0.0.1 >NUL

rem 7. Launch Streamlit UI
start "Streamlit UI" cmd /k "call .venv\Scripts\activate.bat && streamlit run dashboard\app.py"

rem 8. Done – both windows are running
exit
