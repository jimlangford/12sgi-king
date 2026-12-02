# Deploy the circle API to Cloudflare and run the public acceptance checks. Run it yourself in PowerShell 7:
#     pwsh -File deploy.ps1
# It uses the CLOUDFLARE_API_TOKEN variable if one is saved, else asks (input hidden). It never saves or prints it.
# The token needs: Account > Workers Scripts: Edit, D1: Edit.  Zone 12sgi.com > Workers Routes: Edit, Zone: Read.
# Undo: remove the route 12sgi.com/games/api/* in Cloudflare; the site then answers as before.
param(
  [string]$ApiBase = "https://api.cloudflare.com/client/v4",
  [string]$AccountId = "bf6ee6e02e0e78e5336245a048f4221c",
  [switch]$SkipAccept
)
$ErrorActionPreference = "Stop"
$Zone = "12sgi.com"
$Script = "tribegame-circle-api"
$Database = "tribegame-circle"
$Pattern = "12sgi.com/games/api/*"
$Here = $PSScriptRoot

# A stand-in API on this machine (used to test this file) never gets a real token and never runs the public checks.
$StandIn = $ApiBase -match '^http://127\.0\.0\.1:\d+'
if ($StandIn) { $Token = "stand-in-token"; $SkipAccept = $true }
elseif ($ApiBase -ne "https://api.cloudflare.com/client/v4") { throw "The token is only ever sent to api.cloudflare.com." }
else {
  # A saved CLOUDFLARE_API_TOKEN variable (the name Cloudflare's own tools use) is used as is; otherwise ask.
  $Token = @($env:CLOUDFLARE_API_TOKEN, [Environment]::GetEnvironmentVariable("CLOUDFLARE_API_TOKEN", "User")) |
    Where-Object { $_ } | Select-Object -First 1
  if ($Token) { Write-Host "Using the saved CLOUDFLARE_API_TOKEN variable (not shown)." }
  else {
    $secure = Read-Host "Paste the Cloudflare API token, then press Enter (hidden)" -AsSecureString
    $Token = ConvertFrom-SecureString -SecureString $secure -AsPlainText
  }
  if (-not $Token) { throw "No token entered. Nothing was changed." }
}

function Invoke-Cf([string]$Method, [string]$Path, $Body = $null, [string]$Needs = "") {
  $request = @{ Method = $Method; Uri = "$ApiBase$Path"; Headers = @{ Authorization = "Bearer $Token" }
                SkipHttpErrorCheck = $true; StatusCodeVariable = "status"; TimeoutSec = 60 }
  if ($Body -is [System.Net.Http.MultipartFormDataContent]) { $request.Body = $Body }
  elseif ($null -ne $Body) { $request.Body = ($Body | ConvertTo-Json -Depth 8 -Compress); $request.ContentType = "application/json" }
  $reply = Invoke-RestMethod @request
  if ($status -ge 300 -or -not $reply.success) {
    $why = ($reply.errors | ForEach-Object { "$($_.code) $($_.message)" }) -join "; "
    $hint = if ($Needs -and $status -in 401, 403) { " The token is missing: $Needs." } else { "" }
    throw "Cloudflare refused $Method $($Path.Split('?')[0]) (HTTP $status). $why$hint"
  }
  return $reply.result
}

Write-Host "1/6  Finding the $Zone zone"
$zoneInfo = @(Invoke-Cf GET "/zones?name=$Zone" -Needs "Zone > Zone: Read on $Zone") | Select-Object -First 1
if (-not $zoneInfo.id) { throw "The token cannot see the $Zone zone. Nothing was changed." }

# Read everything that could refuse before changing anything.
Write-Host "2/6  Checking routes, Workers and D1 access"
$routes = @(Invoke-Cf GET "/zones/$($zoneInfo.id)/workers/routes" -Needs "Zone > Workers Routes: Edit")
$route = $routes | Where-Object { $_.pattern -eq $Pattern } | Select-Object -First 1
if ($route -and $route.script -ne $Script) { throw "$Pattern already belongs to the Worker '$($route.script)'. Nothing was changed." }
$null = Invoke-Cf GET "/accounts/$AccountId/workers/scripts" -Needs "Account > Workers Scripts: Edit"
$found = @(Invoke-Cf GET "/accounts/$AccountId/d1/database?name=$Database" -Needs "Account > D1: Edit") |
  Where-Object { $_.name -eq $Database } | Select-Object -First 1

Write-Host "3/6  Database $Database"
if (-not $found) { $found = Invoke-Cf POST "/accounts/$AccountId/d1/database" @{ name = $Database } -Needs "Account > D1: Edit" }
$databaseId = $found.uuid
if (-not $databaseId) { throw "Cloudflare returned no database id." }
$schema = (Get-Content (Join-Path $Here "schema.sql") | ForEach-Object { $_ -replace '--.*$', '' }) -join "`n"
foreach ($statement in ($schema -split ';' | ForEach-Object { $_.Trim() } | Where-Object { $_ })) {
  $null = Invoke-Cf POST "/accounts/$AccountId/d1/database/$databaseId/query" @{ sql = $statement } -Needs "Account > D1: Edit"
}

Write-Host "4/6  Uploading the Worker $Script"
$metadata = @{
  main_module = "worker.mjs"; compatibility_date = "2026-06-01"
  bindings = @(@{ type = "d1"; name = "DB"; database_id = $databaseId })
  keep_bindings = @("secret_text", "plain_text")     # sign-in settings added later in the dashboard survive a redeploy
} | ConvertTo-Json -Depth 8 -Compress
$form = [System.Net.Http.MultipartFormDataContent]::new()
$form.Add([System.Net.Http.StringContent]::new($metadata, [System.Text.Encoding]::UTF8, "application/json"), "metadata")
$module = [System.Net.Http.ByteArrayContent]::new([System.IO.File]::ReadAllBytes((Join-Path $Here "worker.mjs")))
$module.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::Parse("application/javascript+module")
$form.Add($module, "worker.mjs", "worker.mjs")
$null = Invoke-Cf PUT "/accounts/$AccountId/workers/scripts/$Script" $form -Needs "Account > Workers Scripts: Edit"

Write-Host "5/6  Route $Pattern"
if (-not $route) { $null = Invoke-Cf POST "/zones/$($zoneInfo.id)/workers/routes" @{ pattern = $Pattern; script = $Script } -Needs "Zone > Workers Routes: Edit" }
$Token = $null

if ($SkipAccept) { Write-Host "6/6  Public checks skipped"; exit 0 }
Write-Host "6/6  Public checks (waiting 15 seconds for the route)"
Start-Sleep -Seconds 15
$bash = @("$env:ProgramFiles\Git\bin\bash.exe", "$env:ProgramFiles\Git\usr\bin\bash.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $bash) { throw "Deployed. Git Bash was not found, so run accept.sh by hand." }
$log = Join-Path $Here "accept-output.txt"
"Run $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') against https://$Zone" | Set-Content $log
& $bash ((Join-Path $Here "accept.sh") -replace '\\', '/') 2>&1 | Tee-Object -FilePath $log -Append
$passed = $LASTEXITCODE -eq 0
Write-Host $(if ($passed) { "Deployed and every public check passed. Output: $log" } else { "Deployed, but a public check failed. Output: $log" })
exit $(if ($passed) { 0 } else { 1 })
