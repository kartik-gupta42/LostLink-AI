$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\backend')
$python = '.\.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Install backend requirements first. See LOCAL_SETUP.md.' }
& $python -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Migration failed. Check the database settings.' }
& $python -m uvicorn main:app --host 127.0.0.1 --port 8017 --no-access-log
