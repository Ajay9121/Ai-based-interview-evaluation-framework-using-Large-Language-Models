# Start all 3 services using Start-Process
$root = "e:\interview\automated-interview"

Write-Host "Starting Python AI Service..." -ForegroundColor Cyan
Start-Process -FilePath "$root\python-ai-service\venv\Scripts\python.exe" `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000" `
    -WorkingDirectory "$root\python-ai-service" `
    -WindowStyle Minimized

Start-Sleep -Seconds 3

Write-Host "Starting Spring Boot Backend..." -ForegroundColor Cyan
$springEnvCmd = "`$env:PYTHON_AI_URL='http://localhost:8000'; `$env:UPLOAD_DIR='../uploads'; `$env:SQLITE_DB_PATH='../data/interview.db'; mvn spring-boot:run"
Start-Process -FilePath "powershell.exe" `
    -ArgumentList "-NoExit", "-Command", "cd '$root\spring-boot-backend'; $springEnvCmd" `
    -WorkingDirectory "$root\spring-boot-backend" `
    -WindowStyle Minimized

Start-Sleep -Seconds 3

Write-Host "Starting Frontend..." -ForegroundColor Cyan
Start-Process -FilePath "powershell.exe" `
    -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm start" `
    -WorkingDirectory "$root\frontend" `
    -WindowStyle Minimized

Write-Host "All services have been launched in background/minimized windows." -ForegroundColor Green
