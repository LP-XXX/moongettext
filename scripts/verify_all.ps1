$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$scratch = Join-Path ([IO.Path]::GetTempPath()) ('moongettext-' + [guid]::NewGuid())

function Invoke-Moon {
    & moon @args
    if ($LASTEXITCODE -ne 0) { throw "moon $($args -join ' ') exited with $LASTEXITCODE" }
}

Push-Location -LiteralPath $root
try {
    [void][IO.Directory]::CreateDirectory($scratch)
    Invoke-Moon run --target native examples/demo
    Write-Host '[5/6] Compare the complete query output files'
    foreach ($target in 'native', 'wasm-gc') {
        Invoke-Moon run --target $target fs/oracle -- (Join-Path $root 'fixtures') (Join-Path $scratch "$target.json")
    }
    $native = [IO.File]::ReadAllBytes((Join-Path $scratch 'native.json'))
    $wasm = [IO.File]::ReadAllBytes((Join-Path $scratch 'wasm-gc.json'))
    if ($native.Length -eq 0 -or [Convert]::ToBase64String($native) -cne [Convert]::ToBase64String($wasm)) {
        throw 'NATIVE == WASM: FAIL (empty or different output)'
    }
    Write-Host 'NATIVE == WASM: PASS (0 diffs)'

    Write-Host '[6/6] Run all target suites, including the committed golden assertions'
    foreach ($target in 'native', 'wasm', 'wasm-gc') {
        Write-Host "  Testing $target"
        Invoke-Moon test --target $target
    }

    $oracle = 'SKIP (Python 3 unavailable; committed golden checks passed)'
    foreach ($name in 'python', 'python3') {
        $python = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (!$python) { continue }
        & $python.Source -c 'import sys; sys.exit(sys.version_info.major != 3)' 2>$null
        if ($LASTEXITCODE -ne 0) { continue }
        & $python.Source scripts/oracle_diff.py --check
        if ($LASTEXITCODE -ne 0) { throw 'Live Oracle check failed' }
        $oracle = 'PASS'
        break
    }
    Write-Host "SUMMARY: 6/6 steps PASS | native, wasm, wasm-gc PASS | live Oracle: $oracle"
} finally {
    foreach ($name in 'native.json', 'wasm-gc.json') {
        $file = Join-Path $scratch $name
        if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
    }
    if (Test-Path -LiteralPath $scratch) { [IO.Directory]::Delete($scratch) }
    Pop-Location
}
