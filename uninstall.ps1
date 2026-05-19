# ProjectTeam plugin uninstall for Claude Code (Windows / PowerShell 5.1+).
#
# Removes the plugin from cache, deregisters from installed_plugins.json,
# removes from enabledPlugins, unregisters the MCP server via `claude mcp remove`,
# and uninstalls the Python package. Also strips any stale mcpServers.projectteam-mcp
# entry left by older broken install.ps1 versions. Leaves the local marketplace
# alone (other local plugins might use it).
$ErrorActionPreference = "Stop"

function Write-JsonUtf8NoBom {
    param([string]$Path, $Object)
    $json = $Object | ConvertTo-Json -Depth 10
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $json, $utf8NoBom)
}

function Invoke-NativeSilent {
    param([string]$FilePath, [string[]]$Arguments)
    $stdoutLog = Join-Path $env:TEMP "pt-uninstall-stdout.log"
    $stderrLog = Join-Path $env:TEMP "pt-uninstall-stderr.log"
    $proc = Start-Process -FilePath $FilePath -ArgumentList $Arguments `
        -NoNewWindow -Wait -PassThru `
        -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog
    return $proc.ExitCode
}

# Handles claude on Windows: prefers the .cmd shim over the .ps1 (Start-Process can't run .ps1).
function Invoke-ClaudeCli {
    param([string[]]$Arguments)
    $cmd = Get-Command claude -ErrorAction SilentlyContinue
    if (-not $cmd) { return -1 }
    $claudePath = $cmd.Source
    if ($claudePath -like "*.ps1") {
        $cmdSibling = $claudePath -replace '\.ps1$', '.cmd'
        if (Test-Path $cmdSibling) { $claudePath = $cmdSibling }
    }
    $stdoutLog = Join-Path $env:TEMP "pt-uninstall-claude-stdout.log"
    $stderrLog = Join-Path $env:TEMP "pt-uninstall-claude-stderr.log"
    $proc = Start-Process -FilePath $claudePath -ArgumentList $Arguments `
        -NoNewWindow -Wait -PassThru `
        -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog
    return $proc.ExitCode
}

$claudeDir = Join-Path $env:USERPROFILE ".claude"
$pluginCacheRoot = Join-Path $claudeDir "plugins\cache\local\projectteam"
$installedPluginsFile = Join-Path $claudeDir "plugins\installed_plugins.json"
$settingsPath = Join-Path $claudeDir "settings.json"
$pluginKey = "projectteam@local"

# 0. Stop any running projectteam-mcp subprocess so pip uninstall can replace the .exe.
$running = Get-Process -Name projectteam-mcp -ErrorAction SilentlyContinue
if ($running) {
    Write-Host "Stopping $($running.Count) running projectteam-mcp process(es)..."
    $running | Stop-Process -Force
    Start-Sleep -Milliseconds 500
}

# 1. Unregister MCP server (the real registration is in ~/.claude.json, managed by claude CLI)
if (Get-Command claude -ErrorAction SilentlyContinue) {
    Write-Host "Unregistering MCP server via claude CLI..."
    $null = Invoke-ClaudeCli -Arguments @("mcp", "remove", "projectteam-mcp", "-s", "user")
}

# 2. Uninstall Python package
Write-Host "Uninstalling projectteam-mcp Python package..."
$null = Invoke-NativeSilent -FilePath "python" -Arguments @("-m", "pip", "uninstall", "projectteam-mcp", "-y")

# 3. Remove plugin cache directories for ALL installed versions
if (Test-Path $pluginCacheRoot) {
    Remove-Item -Recurse -Force $pluginCacheRoot
    Write-Host "Removed plugin cache root: $pluginCacheRoot"
}

# 4. Deregister from installed_plugins.json
if (Test-Path $installedPluginsFile) {
    $installed = Get-Content $installedPluginsFile -Raw | ConvertFrom-Json
    if ($installed.plugins -and ($installed.plugins.PSObject.Properties.Name -contains $pluginKey)) {
        $installed.plugins.PSObject.Properties.Remove($pluginKey)
        Write-JsonUtf8NoBom -Path $installedPluginsFile -Object $installed
        Write-Host "Removed entry from installed_plugins.json"
    }
}

# 5. Update settings.json: remove from enabledPlugins; also strip any stale
# mcpServers.projectteam-mcp entry from older broken install.ps1.
if (Test-Path $settingsPath) {
    $settings = Get-Content $settingsPath -Raw | ConvertFrom-Json
    $changed = $false
    if ($settings.enabledPlugins -and ($settings.enabledPlugins.PSObject.Properties.Name -contains $pluginKey)) {
        $settings.enabledPlugins.PSObject.Properties.Remove($pluginKey)
        $changed = $true
    }
    if ($settings.mcpServers -and ($settings.mcpServers.PSObject.Properties.Name -contains "projectteam-mcp")) {
        $settings.mcpServers.PSObject.Properties.Remove("projectteam-mcp")
        $changed = $true
    }
    if ($changed) {
        Write-JsonUtf8NoBom -Path $settingsPath -Object $settings
        Write-Host "Cleaned up settings.json"
    }
}

Write-Host ""
Write-Host "Uninstall complete. Restart Claude Code to pick up the change."
Write-Host "Note: the SQLite DB at ~/.claude/projectteam.db was left in place."
Write-Host "Delete it manually if you want a clean slate next install."
