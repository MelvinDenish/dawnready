#!/usr/bin/env bash
# Deploy the DawnReady backend stack (no SAM CLI needed — CloudFormation handles the SAM transform).
# Usage: scripts/deploy.sh [AppUrl]
set -euo pipefail
cd "$(dirname "$0")/.."

STACK="${STACK:-dawnready}"
REGION="${AWS_REGION:-ap-south-1}"
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
ART="dawnready-artifacts-${ACCOUNT}-${REGION}"
APP_URL="${1:-${APP_URL:-http://localhost:5173}}"
# Passed explicitly: `cloudformation deploy` otherwise silently reuses the previous parameter value.
MODELS="${BEDROCK_MODEL_IDS:-in.anthropic.claude-haiku-4-5-20251001-v1:0,apac.amazon.nova-pro-v1:0,apac.amazon.nova-lite-v1:0}"

if ! aws s3api head-bucket --bucket "$ART" --region "$REGION" 2>/dev/null; then
  echo "Creating artifact bucket $ART"
  aws s3api create-bucket --bucket "$ART" --region "$REGION" \
    --create-bucket-configuration LocationConstraint="$REGION" >/dev/null
fi

mkdir -p .build
# Build the Lambda bundle with forward-slash paths (Windows-safe) and a content hash for the key.
KEY=$(python scripts/build_lambda.py .build/backend.zip)
aws s3 cp .build/backend.zip "s3://$ART/$STACK/$KEY" --region "$REGION" --only-show-errors

aws cloudformation deploy --region "$REGION" --template-file infra/template.yaml --stack-name "$STACK" \
  --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM CAPABILITY_AUTO_EXPAND \
  --parameter-overrides AppUrl="$APP_URL" CodeBucket="$ART" CodeKey="$STACK/$KEY" BedrockModelIds="$MODELS" ${EXTRA_PARAMS:-} \
  --no-fail-on-empty-changeset

aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" \
  --query "Stacks[0].Outputs" --output json > scripts/.outputs.json
cat scripts/.outputs.json
