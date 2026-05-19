# ProjectTeam plugin install for Claude Code (Windows / PowerShell 5.1+ compatible).
#
# Installs as a plugin (one self-contained folder), not as scattered user-scope
# components. Cleans up the old layout if present.
$ErrorActionPreference = "Stop"

# PS 5.1's Set-Content -Encoding utf8 emits a BOM, which breaks Node's
# JSON.parse (and most other JSON parsers). Use this helper for any JSON
# file Claude Code will read.
function Write-JsonUtf8NoBom {
    param([string]$Path, $Object)
    $json = $Object | ConvertTo-Json -Depth 10
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $json, $utf8NoBom)
}

# Run a native command silently, returning its exit code. Uses Start-Process
# so stderr is redirected at the OS level — PS 5.1's pipeline would wrap
# stderr writes as NativeCommandError under $ErrorActionPreference="Stop".
function Invoke-NativeSilent {
    param([string]$FilePath, [string[]]$Arguments)
    $stdoutLog = Join-Path $env:TEMP "pt-install-stdout.log"
    $stderrLog = Join-Path $env:TEMP "pt-install-stderr.log"
    $proc = Start-Process -FilePath $FilePath -ArgumentList $Arguments `
        -NoNewWindow -Wait -PassThru `
        -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog
    return $proc.ExitCode
}

# Like Invoke-NativeSilent but understands that on Windows `claude` is typically
# an npm-installed .ps1 script (Get-Command resolves to it first). Start-Process
# can't run .ps1 directly. We prefer the sibling .cmd shim (npm always installs
# both) which Start-Process handles natively. Captures stdout/stderr to log
# files so $ErrorActionPreference="Stop" isn't tripped by stderr writes.
function Invoke-ClaudeCli {
    param([string[]]$Arguments, [string]$StdoutLog, [string]$StderrLog)
    $cmd = Get-Command claude -ErrorAction SilentlyContinue
    if (-not $cmd) {
        return @{ ExitCode = -1; Error = "claude CLI not found on PATH" }
    }
    $claudePath = $cmd.Source
    if (-not $StdoutLog) { $StdoutLog = Join-Path $env:TEMP "pt-install-claude-stdout.log" }
    if (-not $StderrLog) { $StderrLog = Join-Path $env:TEMP "pt-install-claude-stderr.log" }

    # Prefer the .cmd shim if it exists (handles its own arg parsing, no PS quoting hell).
    if ($claudePath -like "*.ps1") {
        $cmdSibling = $claudePath -replace '\.ps1$', '.cmd'
        if (Test-Path $cmdSibling) { $claudePath = $cmdSibling }
    }

    $proc = Start-Process -FilePath $claudePath -ArgumentList $Arguments `
        -NoNewWindow -Wait -PassThru `
        -RedirectStandardOutput $StdoutLog -RedirectStandardError $StderrLog
    return @{ ExitCode = $proc.ExitCode; StdoutLog = $StdoutLog; StderrLog = $StderrLog }
}

$src = $PSScriptRoot
$claudeDir = Join-Path $env:USERPROFILE ".claude"
$pluginCache = Join-Path $claudeDir "plugins\cache\local\projectteam\1.0.0"
$marketplaceDir = Join-Path $claudeDir "plugins\marketplaces\local"
$installedPluginsFile = Join-Path $claudeDir "plugins\installed_plugins.json"
$knownMarketplacesFile = Join-Path $claudeDir "plugins\known_marketplaces.json"
$settingsPath = Join-Path $claudeDir "settings.json"
$pluginKey = "projectteam@local"

# 1. Verify Python on PATH (fail fast)
try {
    $pyVersion = & python --version 2>&1
    Write-Host "Python detected: $pyVersion"
} catch {
    Write-Error "Python not found on PATH. Install Python 3.11+ and re-run."
    exit 1
}

# 1a. Stop any running projectteam-mcp subprocess (from a live Claude Code session).
# Otherwise pip can't replace projectteam-mcp.exe — WinError 32 (file in use).
$running = Get-Process -Name projectteam-mcp -ErrorAction SilentlyContinue
if ($running) {
    Write-Host "Stopping $($running.Count) running projectteam-mcp process(es)..."
    $running | Stop-Process -Force
    Start-Sleep -Milliseconds 500
}

# 2. Uninstall any prior projectteam-mcp pip install (points at old path)
Write-Host "Uninstalling any prior projectteam-mcp Python package..."
$exit = Invoke-NativeSilent -FilePath "python" -Arguments @("-m", "pip", "uninstall", "projectteam-mcp", "-y")
if ($exit -ne 0) {
    Write-Host "  (no prior install to remove)"
}

# 3. Clean up the old per-component install (from the pre-plugin install.ps1)
Write-Host "Cleaning up any prior per-component install..."
$oldSkill = Join-Path $claudeDir "skills\projectteam"
$oldMcp = Join-Path $claudeDir "mcp-servers\projectteam-mcp"
if (Test-Path $oldSkill) {
    Remove-Item -Recurse -Force $oldSkill
    Write-Host "  Removed $oldSkill"
}
if (Test-Path $oldMcp) {
    Remove-Item -Recurse -Force $oldMcp
    Write-Host "  Removed $oldMcp"
}
$oldAgentsDir = Join-Path $claudeDir "agents"
if (Test-Path $oldAgentsDir) {
    Get-ChildItem -Path $oldAgentsDir -Filter "pt-*.md" -ErrorAction SilentlyContinue | ForEach-Object {
        Remove-Item -Force $_.FullName
        Write-Host "  Removed $($_.Name)"
    }
}

# 4. Copy plugin contents into cache location
Write-Host "Installing plugin to cache..."
if (Test-Path $pluginCache) { Remove-Item -Recurse -Force $pluginCache }
New-Item -ItemType Directory -Force -Path $pluginCache | Out-Null
foreach ($sub in @(".claude-plugin", "skills", "agents", "commands", "mcp-servers")) {
    $srcSub = Join-Path $src $sub
    if (Test-Path $srcSub) {
        Copy-Item -Recurse $srcSub (Join-Path $pluginCache $sub)
    }
}
Write-Host "  Plugin files at: $pluginCache"

# 5. Reinstall projectteam-mcp Python package from new path
$pluginMcpPath = Join-Path $pluginCache "mcp-servers\projectteam-mcp"
Push-Location $pluginMcpPath
$exit = Invoke-NativeSilent -FilePath "python" -Arguments @("-m", "pip", "install", "-e", ".")
Pop-Location
if ($exit -ne 0) {
    Write-Error "pip install failed (exit $exit). See $env:TEMP\pt-install-stderr.log."
    exit $exit
}
Write-Host "Reinstalled projectteam-mcp from $pluginMcpPath"

# 6. Create local marketplace metadata if missing
New-Item -ItemType Directory -Force -Path $marketplaceDir | Out-Null
$marketplaceJson = Join-Path $marketplaceDir ".claude-plugin\marketplace.json"
New-Item -ItemType Directory -Force -Path (Split-Path $marketplaceJson) | Out-Null
# Always (re)write so any prior BOM-tainted version is replaced
$marketplace = [PSCustomObject]@{
    name = "local"
    owner = [PSCustomObject]@{ name = "local" }
    plugins = @(
        [PSCustomObject]@{
            name = "projectteam"
            source = "."
            description = "Multi-agent orchestration"
            version = "1.0.0"
        }
    )
}
Write-JsonUtf8NoBom -Path $marketplaceJson -Object $marketplace
Write-Host "Wrote local marketplace metadata"

# 7. Register marketplace in known_marketplaces.json
if (Test-Path $knownMarketplacesFile) {
    $known = Get-Content $knownMarketplacesFile -Raw | ConvertFrom-Json
} else {
    $known = [PSCustomObject]@{}
}
if (-not ($known.PSObject.Properties.Name -contains "local")) {
    $localEntry = [PSCustomObject]@{
        source = [PSCustomObject]@{ source = "filesystem"; path = $marketplaceDir }
        installLocation = $marketplaceDir
        lastUpdated = (Get-Date -Format "o")
    }
    $known | Add-Member -NotePropertyName "local" -NotePropertyValue $localEntry -Force
}
# Always rewrite (no-op if no change) to strip any BOM left by a prior install
Write-JsonUtf8NoBom -Path $knownMarketplacesFile -Object $known
Write-Host "Registered local marketplace in known_marketplaces.json"

# 8. Register plugin install in installed_plugins.json
if (Test-Path $installedPluginsFile) {
    $installed = Get-Content $installedPluginsFile -Raw | ConvertFrom-Json
} else {
    $installed = [PSCustomObject]@{ version = 2; plugins = [PSCustomObject]@{} }
}
if (-not ($installed.PSObject.Properties.Name -contains "plugins")) {
    $installed | Add-Member -NotePropertyName "plugins" -NotePropertyValue ([PSCustomObject]@{}) -Force
}
$nowIso = (Get-Date -Format "o")
$pluginEntry = [PSCustomObject]@{
    scope = "user"
    installPath = $pluginCache
    version = "1.0.0"
    installedAt = $nowIso
    lastUpdated = $nowIso
}
$installed.plugins | Add-Member -NotePropertyName $pluginKey -NotePropertyValue @($pluginEntry) -Force
Write-JsonUtf8NoBom -Path $installedPluginsFile -Object $installed
Write-Host "Registered plugin in installed_plugins.json"

# 9. Update settings.json: enabledPlugins only.
# (mcpServers in settings.json is NOT a supported config location — Claude Code
# reads MCP registrations from ~/.claude.json, which is managed by `claude mcp add`.
# That's handled in step 10. Any stale mcpServers.projectteam-mcp entry from a
# previous broken install is cleaned up here.)
if (Test-Path $settingsPath) {
    $settings = Get-Content $settingsPath -Raw | ConvertFrom-Json
} else {
    $settings = [PSCustomObject]@{}
}
if (-not ($settings.PSObject.Properties.Name -contains "enabledPlugins")) {
    $settings | Add-Member -NotePropertyName "enabledPlugins" -NotePropertyValue ([PSCustomObject]@{}) -Force
}
$settings.enabledPlugins | Add-Member -NotePropertyName $pluginKey -NotePropertyValue $true -Force

# Strip the stale mcpServers.projectteam-mcp entry left by older install.ps1 versions.
if ($settings.PSObject.Properties.Name -contains "mcpServers") {
    if ($settings.mcpServers.PSObject.Properties.Name -contains "projectteam-mcp") {
        $settings.mcpServers.PSObject.Properties.Remove("projectteam-mcp")
        Write-Host "  Cleaned up stale mcpServers.projectteam-mcp entry in settings.json"
    }
}

Write-JsonUtf8NoBom -Path $settingsPath -Object $settings
Write-Host "Updated settings.json (enabledPlugins only)"

# 10. Register the MCP server via `claude mcp add` — the real registration mechanism.
# Claude Code reads MCP servers from ~/.claude.json, which `claude mcp add` manages.
# Writing mcpServers into ~/.claude/settings.json (as older install.ps1 did) is silently
# ignored.
Write-Host ""
Write-Host "Registering projectteam-mcp via claude CLI..."

# Resolve the pip-installed entry-point executable.
$mcpExeCmd = Get-Command projectteam-mcp -ErrorAction SilentlyContinue
if (-not $mcpExeCmd) {
    Write-Error "projectteam-mcp executable not found on PATH after pip install. Aborting."
    exit 1
}
$mcpExe = $mcpExeCmd.Source
Write-Host "  Executable: $mcpExe"

# Verify the claude CLI is available.
if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    Write-Error "claude CLI not found on PATH. Install Claude Code, then re-run."
    exit 1
}

# Idempotent: remove any prior registration before adding.
$null = Invoke-ClaudeCli -Arguments @("mcp", "remove", "projectteam-mcp", "-s", "user")

# Register. Use --scope user so it's available across projects.
$addResult = Invoke-ClaudeCli -Arguments @("mcp", "add", "-s", "user", "projectteam-mcp", "--", $mcpExe)
if ($addResult.ExitCode -ne 0) {
    $errBody = Get-Content $addResult.StderrLog -Raw -ErrorAction SilentlyContinue
    Write-Error "claude mcp add failed (exit $($addResult.ExitCode)). stderr: $errBody"
    exit $addResult.ExitCode
}

# Self-heal: `claude mcp add` (via cmd.exe → cmd's argv re-parsing) splits
# paths with spaces. The registration ends up as command="C:\Users\Mohamed",
# args=["Amine\..."]. Rewrite the entry directly with the correct shape.
$claudeJsonPath = Join-Path $env:USERPROFILE ".claude.json"
if (Test-Path $claudeJsonPath) {
    $cj = Get-Content $claudeJsonPath -Raw | ConvertFrom-Json
    if ($cj.PSObject.Properties.Name -contains "mcpServers" -and
        $cj.mcpServers.PSObject.Properties.Name -contains "projectteam-mcp") {
        # Replace with the canonical shape: full path as command, no args.
        $cj.mcpServers."projectteam-mcp" = [PSCustomObject]@{
            type    = "stdio"
            command = $mcpExe
            args    = @()
            env     = [PSCustomObject]@{}
        }
        Write-JsonUtf8NoBom -Path $claudeJsonPath -Object $cj
        Write-Host "  Self-healed registration in ~/.claude.json (full path preserved)"
    }
}

# Sanity check: claude mcp list should now mention projectteam-mcp.
$listStdoutLog = Join-Path $env:TEMP "pt-install-mcp-list-stdout.log"
$listStderrLog = Join-Path $env:TEMP "pt-install-mcp-list-stderr.log"
$listResult = Invoke-ClaudeCli -Arguments @("mcp", "list") -StdoutLog $listStdoutLog -StderrLog $listStderrLog
$listOutput = (Get-Content $listStdoutLog -Raw -ErrorAction SilentlyContinue) + (Get-Content $listStderrLog -Raw -ErrorAction SilentlyContinue)
if (-not ($listOutput -match "projectteam-mcp")) {
    Write-Error "Verification failed: 'claude mcp list' does not show projectteam-mcp. See $listStdoutLog and $listStderrLog."
    exit 1
}
Write-Host "  Verified: projectteam-mcp appears in 'claude mcp list'."

Write-Host ""
Write-Host "Install complete. Restart Claude Code to pick up the plugin and MCP server."
Write-Host "Then: /pt   or   /programdirector   or   @pt-planner ..."
Write-Host ""
Write-Host "To make changes during development:"
Write-Host "  1. Edit files in $src"
Write-Host "  2. Re-run .\install.ps1 (it overwrites the cache cleanly)"
Write-Host "  3. Restart Claude Code"
