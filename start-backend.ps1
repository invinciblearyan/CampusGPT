$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not $env:CAMPUS_EMBEDDINGS) { $env:CAMPUS_EMBEDDINGS = "minilm" }
& ".\.venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
