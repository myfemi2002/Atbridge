$urls = @("http://localhost:8000/api/v1/health", "http://localhost:8000/api/v1/ready", "http://127.0.0.1:5173")
foreach ($url in $urls) {
  try { $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5; Write-Output "$url $($response.StatusCode)" }
  catch { Write-Output "$url FAILED: $($_.Exception.Message)" }
}
