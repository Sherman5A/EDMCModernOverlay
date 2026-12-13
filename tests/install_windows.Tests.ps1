$pester = Get-Module -ListAvailable -Name Pester | Where-Object { $_.Version -ge [version]'5.5.0' } | Select-Object -First 1
if (-not $pester) {
    Write-Error "Pester 5.5.0+ is required to run these tests. Install with: Install-Module Pester -MinimumVersion 5.5.0 -Scope CurrentUser"
    return
}
$pesterVersion = $pester.Version.ToString()
Write-Host "Using Pester $pesterVersion"

$ErrorActionPreference = 'Stop'

$testPath = $null
if ($PSCommandPath) { $testPath = $PSCommandPath }
elseif ($MyInvocation.MyCommand.Path) { $testPath = $MyInvocation.MyCommand.Path }
elseif ($PSScriptRoot) { $testPath = Join-Path $PSScriptRoot (Split-Path -Leaf $MyInvocation.MyCommand.Path) }

if (-not $testPath) {
    try {
        $gitRoot = (git rev-parse --show-toplevel 2>$null)
        if ($gitRoot) {
            $testPath = Join-Path $gitRoot 'tests\install_windows.Tests.ps1'
        }
    } catch { }
}
if (-not $testPath -and $env:GITHUB_WORKSPACE) {
    $testPath = Join-Path $env:GITHUB_WORKSPACE 'tests\install_windows.Tests.ps1'
}

if (-not $testPath) {
    throw "Unable to determine test file path (PSCommandPath/MyInvocation/PSScriptRoot unavailable)."
}
$here = Split-Path -Parent $testPath
$repoRoot = Split-Path -Parent $here
$script:ResolvedTestPath = $testPath
$script:ResolvedRepoRoot = $repoRoot
$env:TEST_RESOLVED_PATH = $testPath
$env:TEST_RESOLVED_ROOT = $repoRoot
Write-Host "Test path: $testPath"
Write-Host "Repo root: $repoRoot"
$env:MODERN_OVERLAY_INSTALLER_IMPORT = '1'
$env:MODERN_OVERLAY_INSTALLER_SKIP_PIP = '1'

Describe 'Install-Dependencies' {
    BeforeAll {
        $env:MODERN_OVERLAY_INSTALLER_IMPORT = '1'
        $env:MODERN_OVERLAY_INSTALLER_SKIP_PIP = '1'
        $repoRootLocal = $script:ResolvedRepoRoot
        if (-not $repoRootLocal -and $env:TEST_RESOLVED_ROOT) {
            $repoRootLocal = $env:TEST_RESOLVED_ROOT
        }
        if (-not $repoRootLocal -and (git rev-parse --show-toplevel 2>$null)) {
            $repoRootLocal = (git rev-parse --show-toplevel 2>$null)
        }
        if (-not $repoRootLocal -and $env:GITHUB_WORKSPACE) {
            $repoRootLocal = $env:GITHUB_WORKSPACE
        }
        if (-not $repoRootLocal) {
            throw "Unable to resolve repo root in BeforeAll."
        }
        $installerPath = Join-Path $repoRootLocal 'scripts/install_windows.ps1'
        if (-not (Test-Path -LiteralPath $installerPath)) {
            throw "Installer not found at '$installerPath'."
        }
        Write-Host "Installer path: $installerPath"
        . $installerPath
    }

    BeforeEach {
        $pythonSpecValue = [pscustomobject]@{ Command = 'python'; PrefixArgs = @() }
        $PythonSpec = $pythonSpecValue
        $global:PythonSpec = $pythonSpecValue
    }

    AfterEach {
        Remove-Item Env:MODERN_OVERLAY_INSTALLER_SKIP_PIP -ErrorAction SilentlyContinue
        $env:MODERN_OVERLAY_INSTALLER_SKIP_PIP = '1'
    }

    It 'installs dependencies into system Python and records its path outside the plugin' {
        $target = Join-Path $TestDrive 'plugin'
        $requirements = Join-Path $target 'overlay_client\requirements\base.txt'
        $stateRoot = Join-Path $TestDrive 'localappdata'
        New-Item -ItemType Directory -Path (Split-Path -Parent $requirements) -Force | Out-Null
        New-Item -ItemType File -Path $requirements -Force | Out-Null
        $env:LOCALAPPDATA = $stateRoot
        $env:MODERN_OVERLAY_INSTALLER_SKIP_PIP = '0'

        Mock -CommandName 'Get-PythonExecutable' { 'C:\Python\python.exe' }
        Mock -CommandName 'Invoke-Python' { $global:LASTEXITCODE = 0 }

        Install-Dependencies -TargetDir $target

        Should -Invoke 'Invoke-Python' -Exactly 1 -ParameterFilter {
            $Arguments -contains '-m' -and $Arguments -contains 'pip' -and
            $Arguments -contains '--user' -and $Arguments -contains $requirements
        }
        $pythonPathFile = Join-Path $stateRoot 'EDMarketConnector\EDMCModernOverlay\overlay_python.txt'
        (Get-Content -LiteralPath $pythonPathFile -Raw) | Should -Be 'C:\Python\python.exe'
        Test-Path (Join-Path $target 'overlay_client\.venv') | Should -BeFalse
    }

    It 'migrates legacy groupings into user state during updates' {
        $parent = Join-Path $TestDrive 'plugins'
        $dest = Join-Path $parent 'EDMCModernOverlay'
        $source = Join-Path $TestDrive 'payload\EDMCModernOverlay'
        $stateRoot = Join-Path $TestDrive 'localappdata'
        $legacyGroupings = Join-Path $dest 'overlay_groupings.user.json'
        $stateGroupings = Join-Path $stateRoot 'EDMarketConnector\EDMCModernOverlay\overlay_groupings.user.json'
        New-Item -ItemType Directory -Path $dest -Force | Out-Null
        New-Item -ItemType Directory -Path $source -Force | Out-Null
        New-Item -ItemType File -Path (Join-Path $source 'load.py') -Force | Out-Null
        Set-Content -LiteralPath $legacyGroupings -Value '{"groups":[]}' -Encoding UTF8
        $env:LOCALAPPDATA = $stateRoot
        $env:EDMC_OVERLAY_STATE_DIR = $stateRoot
        Mock -CommandName 'Verify-Checksums' {}

        Update-ExistingInstall -SourceDir $source -DestDir $dest

        Get-Content -LiteralPath $stateGroupings -Raw | Should -Match '"groups"'
        Test-Path $legacyGroupings | Should -BeFalse
    }
}
