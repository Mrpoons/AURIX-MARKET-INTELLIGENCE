$ErrorActionPreference = "Stop"

$root = "C:\Users\Administrator\Desktop\AURIX-MARKET-INTELLIGENCE"
$python = Join-Path $root ".venv\Scripts\python.exe"

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue

if ($listener) {
    exit 0
}

Start-Process -FilePath $python `
    -ArgumentList @("-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000") `
    -WorkingDirectory $root `
    -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $root "backend-out.log") `
    -RedirectStandardError (Join-Path $root "backend-error.log")
