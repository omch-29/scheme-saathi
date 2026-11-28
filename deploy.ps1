# Windows deploy script. Reads AWS keys from .env, then deploys Scheme Saathi.
# Run from the project folder in the VS Code terminal:
#   powershell -ExecutionPolicy Bypass -File .\deploy.ps1
$ErrorActionPreference = "Stop"

# ---- load .env into this session (AWS CLI and SAM read these automatically) ----
if (Test-Path ".env") {
  foreach ($line in Get-Content ".env") {
    $t = $line.Trim()
    if ($t -eq "" -or $t.StartsWith("#") -or -not $t.Contains("=")) { continue }
    $k, $v = $t.Split("=", 2)
    [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim().Trim('"').Trim("'"), "Process")
  }
} else {
  Write-Host "No .env file found. Copy .env.example to .env and add your keys." -ForegroundColor Yellow
  exit 1
}

$Stack  = if ($env:STACK) { $env:STACK } else { "scheme-saathi" }
$Region = if ($env:AWS_DEFAULT_REGION) { $env:AWS_DEFAULT_REGION } else { "ap-south-1" }

function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed (see the error above)" } }
function Out($key) {
  aws cloudformation describe-stacks --stack-name $Stack --region $Region `
    --query "Stacks[0].Outputs[?OutputKey=='$key'].OutputValue" --output text
}

Write-Host "==> Checking your AWS login"
aws sts get-caller-identity --region $Region | Out-Null
Check "AWS login (check the keys in .env)"

Write-Host "==> Building"
sam build --template-file template.yaml
Check "sam build"

Write-Host "==> Deploying stack '$Stack' to $Region (CloudFront takes 5-10 minutes)"
sam deploy --stack-name $Stack --region $Region --resolve-s3 --capabilities CAPABILITY_IAM `
  --no-confirm-changeset --no-fail-on-empty-changeset
Check "sam deploy"

$Bucket = Out "SiteBucketName"
$Dist   = Out "DistributionId"
$Url    = Out "SiteUrl"

Write-Host "==> Uploading website to s3://$Bucket"
aws s3 sync frontend/ "s3://$Bucket/" --delete --region $Region
Check "S3 upload"

Write-Host "==> Clearing CloudFront cache"
aws cloudfront create-invalidation --distribution-id $Dist --paths "/*" | Out-Null
Check "CloudFront invalidation"

Write-Host ""
Write-Host "Live URL: $Url" -ForegroundColor Green
Write-Host "Health:   $Url/api/health"
