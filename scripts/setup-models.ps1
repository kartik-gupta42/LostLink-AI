[CmdletBinding()]
param([switch]$Offline)
$ErrorActionPreference = "Stop"
Push-Location (Join-Path $PSScriptRoot "..\backend")
$previous = $env:TEST_MODELS
try {
    $python = ".\.venv\Scripts\python.exe"
    if (!(Test-Path $python)) {
        if ($Offline) { throw "Install the AI requirements before running offline checks." }
        py -3.12 -m venv .venv
        if ($LASTEXITCODE) { throw "Could not create a Python 3.12 environment." }
    }
    if (!$Offline) {
        & $python -m pip install -r requirements-ai.txt
        if ($LASTEXITCODE) { throw "Dependency installation failed." }
        & $python check_models.py --download
        if ($LASTEXITCODE) { throw "Model download or inference failed. The engine setting was left unchanged." }
    }
    & $python check_models.py
    if ($LASTEXITCODE) { throw "Offline inference failed. Check the model cache." }
    $env:TEST_MODELS = "1"
    & $python -m pytest -q test_workflow.py::test_semantic_models
    if ($LASTEXITCODE) { throw "Semantic API test failed." }
    Write-Host "Both models passed. See LOCAL_SETUP.md to reindex and switch engines."
} finally {
    $env:TEST_MODELS = $previous
    Pop-Location
}
