#!/usr/bin/env pwsh
# GhostTerminal — One-command deployment
# Prerequisites (one-time):
#   railway login
#   vercel login
# Usage: .\deploy.ps1
# Or with explicit backend URL: .\deploy.ps1 -BackendUrl https://xxx.up.railway.app

param(
    [string]$BackendUrl = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Continue"

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  GHOSTTERMINAL DEPLOYMENT" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# --- 1. Push latest code ---
Write-Host "[1/4] Pushing to GitHub..." -ForegroundColor Green
git push origin master
if ($LASTEXITCODE -ne 0) { Write-Error "Git push failed"; exit 1 }

# --- 2. Deploy backend to Railway ---
if (-not $BackendUrl) {
    Write-Host ""
    Write-Host "[2/4] Deploying backend to Railway..." -ForegroundColor Green
    Push-Location backend
    # Initialize/attach Railway project (first run creates it; subsequent runs redeploy)
    railway up 2>&1 | Out-Host
    $domain = railway domain 2>$null
    if ($domain) { $BackendUrl = "$domain".Trim() }
    Pop-Location
    if (-not $BackendUrl) {
        Write-Host "Backend URL not detected automatically." -ForegroundColor Yellow
        Write-Host "Run 'railway domain' in backend/, then rerun with -BackendUrl <url>" -ForegroundColor Yellow
        exit 1
    }
}
Write-Host "Backend URL: $BackendUrl" -ForegroundColor Green

# --- 3. Deploy frontend to Vercel (with API base baked in) ---
Write-Host ""
Write-Host "[3/4] Deploying frontend to Vercel..." -ForegroundColor Green
Push-Location frontend
$env:VITE_API_BASE = $BackendUrl.TrimEnd("/")
Write-Host "Building with VITE_API_BASE=$($env:VITE_API_BASE)"
npm run build
if ($LASTEXITCODE -ne 0) { Write-Error "Frontend build failed"; Pop-Location; exit 1 }

# Deploy the built output directly
npx vercel deploy --prod --prebuilt --yes 2>&1 | Select-Object -Last 5
$frontendUrl = npx vercel ls 2>&1 | Select-String "https://" | Select-Object -First 1
Pop-Location
Write-Host "Frontend URL: $frontendUrl" -ForegroundColor Green

# --- 4. Health check ---
Write-Host ""
Write-Host "[4/4] Health check..." -ForegroundColor Green
$healthUrl = $BackendUrl.TrimEnd("/") + "/health"
try {
    $h = Invoke-RestMethod $healthUrl -TimeoutSec 60
    Write-Host "Backend healthy: status=$($h.status) v$($h.version)" -ForegroundColor Green
} catch {
    Write-Warning "Backend not responding yet — free tiers need up to 60s cold start. Retry: Invoke-RestMethod $healthUrl"
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  DEPLOYMENT COMPLETE" -ForegroundColor Cyan
Write-Host "  Frontend : $frontendUrl" -ForegroundColor Green
Write-Host "  Backend  : $BackendUrl" -ForegroundColor Green
Write-Host "  Health   : $healthUrl" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Verify the deployed app opens and /health returns ok before submitting." -ForegroundColor Yellow
