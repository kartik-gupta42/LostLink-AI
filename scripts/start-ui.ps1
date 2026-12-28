$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\frontend')
npm.cmd run build
if ($LASTEXITCODE -ne 0) { throw 'Build failed. Check npm install output.' }
npm.cmd run preview
