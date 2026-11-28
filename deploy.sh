#!/usr/bin/env bash
# One-command deploy of Scheme Saathi to AWS (Mumbai region by default).
# Prereqs: AWS CLI + AWS SAM CLI installed, and `aws configure` done with your account.
set -euo pipefail

STACK="${STACK:-scheme-saathi}"
REGION="${REGION:-ap-south-1}"

echo "==> Building"
sam build --template-file template.yaml

echo "==> Deploying stack '$STACK' to $REGION"
sam deploy \
  --stack-name "$STACK" \
  --region "$REGION" \
  --resolve-s3 \
  --capabilities CAPABILITY_IAM \
  --no-confirm-changeset \
  --no-fail-on-empty-changeset

out() {
  aws cloudformation describe-stacks --stack-name "$STACK" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text
}

BUCKET="$(out SiteBucketName)"
DIST="$(out DistributionId)"
URL="$(out SiteUrl)"

echo "==> Uploading website to s3://$BUCKET"
aws s3 sync frontend/ "s3://$BUCKET/" --delete --region "$REGION"

echo "==> Clearing CloudFront cache"
aws cloudfront create-invalidation --distribution-id "$DIST" --paths "/*" >/dev/null

echo
echo "Live URL: $URL"
echo "Health:   $URL/api/health"
