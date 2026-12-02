Set-PSDebug -Off
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$bestDealToken = $env:BEST_DEAL_TOKEN
if ([string]::IsNullOrEmpty($bestDealToken)) {
    Write-Output 'Set BEST_DEAL_TOKEN using the token from your interviewer.'
    exit 1
}
if ($bestDealToken -cnotmatch '^[A-Za-z0-9._-]+$') {
    Write-Output 'Copy the exercise token exactly, without spaces or quotes.'
    exit 1
}

$bestDealStatus = $null
try {
    $bestDealResponse = Invoke-WebRequest -UseBasicParsing -Method Get `
        -Uri 'https://not-a-startup-interview.com/api/v1/exercises/best-deal-in-town/cards/TRG1_01_NF' `
        -Headers @{ Authorization = "Bearer $bestDealToken" } `
        -TimeoutSec 15 -MaximumRedirection 0
    $bestDealStatus = [int]$bestDealResponse.StatusCode
} catch {
    $bestDealResponseProperty = $_.Exception.PSObject.Properties['Response']
    if ($null -ne $bestDealResponseProperty -and $null -ne $bestDealResponseProperty.Value) {
        $bestDealStatus = [int]$bestDealResponseProperty.Value.StatusCode
    } else {
        Write-Output 'API connection failed. Check network/TLS setup with your interviewer; keep certificate verification enabled.'
        exit 1
    }
}

switch ($bestDealStatus) {
    200 { Write-Output 'API access is ready (HTTP 200).'; exit 0 }
    401 { Write-Output 'API authentication failed (HTTP 401). Check the token and expiry with your interviewer.' }
    429 { Write-Output 'API rate limit reached (HTTP 429). Wait at least one second before trying again.' }
    { $_ -in 502, 503 } { Write-Output "API temporarily unavailable (HTTP $bestDealStatus). Tell your interviewer before retrying." }
    default { Write-Output "API check failed (HTTP $bestDealStatus). Tell your interviewer." }
}
exit 1
