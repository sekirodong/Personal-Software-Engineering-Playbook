param(
    [Parameter(Mandatory = $true)][string]$Target,
    [string]$Name = "",
    [ValidateSet("web", "ai-app", "cli", "lib")][string]$Profile = "web",
    [switch]$Force,
    [switch]$NoGit
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$bootstrap = Join-Path $here "bootstrap.py"

$candidates = @(
    "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe",
    (Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source)
)
$py = $candidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $py) { throw "Python not found. Set PATH or install Python 3.11+." }

if (-not $Name) { $Name = Split-Path -Leaf (Resolve-Path $Target -ErrorAction SilentlyContinue) }
$argsList = @($bootstrap, "--target", $Target, "--name", $Name, "--profile", $Profile)
if ($Force) { $argsList += "--force" }
if ($NoGit) { $argsList += "--no-git" }

Write-Host "Initializing $Target (profile=$Profile)" -ForegroundColor Cyan
& $py @argsList
exit $LASTEXITCODE
