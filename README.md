# Twiggy Genie
Order food from any AI assistant, over MCP. Status: foundation (catalogue, health check, diet and allergen rules).

## Run on Windows (PowerShell, from the project folder)
Needs Python 3.12, Node 24 LTS and PostgreSQL 17.

    & "C:\Program Files\PostgreSQL\17\bin\createdb.exe" -U postgres twiggy
    Copy-Item .env.example .env   # then put your password in .env
    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r backend\requirements.txt
    cd backend
    ..\.venv\Scripts\alembic upgrade head
    ..\.venv\Scripts\python ..\scripts\seed.py
    ..\.venv\Scripts\python -m pytest -q
    ..\.venv\Scripts\uvicorn app.main:app --reload

Second terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Stop either server with Ctrl+C.
