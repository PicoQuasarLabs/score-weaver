# Windows x64 starter for hosts with neither Python nor uv.
[CmdletBinding()]
param([switch]$Upgrade, [switch]$SkipModels, [string]$Project)
$ErrorActionPreference = 'Stop'
if (-not [Environment]::Is64BitOperatingSystem -or [Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'Use install.py on other platforms.'
}
$cache = if ($env:SCORE_WEAVER_CACHE) { $env:SCORE_WEAVER_CACHE } else { Join-Path $HOME '.cache\score-weaver' }
$tools = Join-Path $cache 'starter-uv-0.12.3'
$uv = Join-Path $tools 'uv.exe'
$exeHash = '68A22CBAB1674647BCDA32120B214E6480F875414E3333F49F87AE99B4B0E0FA'
if (-not (Test-Path -LiteralPath $uv)) {
    New-Item -ItemType Directory -Path $tools -Force | Out-Null
    $file = Join-Path $tools ([guid]::NewGuid().ToString() + '.whl')
    $url = 'https://files.pythonhosted.org/packages/59/ed/3f816f972357578f1a21afdff8af9c93e87416afd0e150fc60be7eb280ab/uv-0.12.3-py3-none-win_amd64.whl'
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $file -TimeoutSec 300
        if ((Get-FileHash -LiteralPath $file).Hash -ne 'aeafd6e02b9a8d8beb447040bfc57ab172bdf244208f7147b4f7bbc327135797') {
            throw 'uv package checksum mismatch.'
        }
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $zip = [IO.Compression.ZipFile]::OpenRead($file)
        try {
            $entry = $zip.Entries | Where-Object { $_.Name -eq 'uv.exe' }
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $uv, $false)
        } finally { $zip.Dispose() }
    } finally {
        if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
    }
}
if ((Get-FileHash -LiteralPath $uv).Hash -ne $exeHash) { throw 'uv executable checksum mismatch.' }
$cli = @('run','--no-project','--python','3.11','python','-B',(Join-Path $PSScriptRoot 'install.py'))
if ($Upgrade) { $cli += '--upgrade' }
if (-not $SkipModels) { $cli += '--models' }
if ($Project) { $cli += @('--project', $Project) }
$previous = $env:PATH
try {
    $env:PATH = "$tools;$previous"
    & $uv --system-certs @cli
    if ($LASTEXITCODE -ne 0) { throw "ScoreWeaver setup exited with code $LASTEXITCODE" }
} finally { $env:PATH = $previous }
