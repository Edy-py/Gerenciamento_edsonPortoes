# Troca as senhas do sistema. Salva somente os hashes, fora do Git.
# Uso: powershell -ExecutionPolicy Bypass -File .\alterar_senhas.ps1
$ErrorActionPreference = 'Stop'

$python = Join-Path $PSScriptRoot 'venv\Scripts\python.exe'
if (-not (Test-Path $python)) { $python = 'python' }

& $python (Join-Path $PSScriptRoot 'scripts\gerar_usuarios.py')
exit $LASTEXITCODE
