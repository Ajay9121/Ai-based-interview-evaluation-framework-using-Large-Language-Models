# ─── Start All Services (Python AI, Spring Boot, React Frontend) ─────────────
Write-Host "🚀 Starting AI Interview Platform Services..." -ForegroundColor Cyan

# 1. Python AI Service (port 8000)
Write-Host "`n[1/3] Starting Python AI Service on port 8000..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$PSScriptRoot\python-ai-service'; .\venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload"
) -WindowStyle Normal

Start-Sleep -Seconds 2

# 2. Spring Boot Backend (port 8081)
Write-Host "[2/3] Starting Spring Boot Backend on port 8081..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$PSScriptRoot\spring-boot-backend'; `$env:PYTHON_AI_URL='http://localhost:8000'; `$env:UPLOAD_DIR='../uploads'; `$env:SQLITE_DB_PATH='../data/interview.db'; mvn spring-boot:run"
) -WindowStyle Normal

Start-Sleep -Seconds 2

# 3. React Frontend (port 3000)
Write-Host "[3/3] Starting React Frontend on port 3000..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$PSScriptRoot\frontend'; npm start"
) -WindowStyle Normal

Write-Host "`n✅ All services launching in separate windows!" -ForegroundColor Green
Write-Host "   Frontend       → http://localhost:3000" -ForegroundColor Cyan
Write-Host "   Spring Boot    → http://localhost:8081/api/auth/login" -ForegroundColor Gray
Write-Host "   Python AI      → http://localhost:8000/health" -ForegroundColor Gray
