#!/usr/bin/env bash
#
# Deploys (or rolls back) the Faculty Course Management Portal on the EC2
# instance using docker-compose.prod.yml and images from GHCR.
#
# Usage on the EC2 instance:
#   bash ~/faculty-portal/deploy.sh <image-tag>                 # images are public
#   echo "$TOKEN" | bash ~/faculty-portal/deploy.sh <tag> <user> # private images:
#                                                                 # token read from stdin
#
# <image-tag> is the full Git commit SHA that GitHub Actions used as the tag.
# The GitHub Actions deploy job calls this script with the token of the
# current workflow run on stdin (never on the command line), and the script
# always logs out of GHCR again when it finishes.
#
# Rollback example:  bash ~/faculty-portal/deploy.sh "$(cat ~/faculty-portal/previous_tag)"

set -euo pipefail

TAG="${1:?Usage: deploy.sh <image-tag> [registry-user]}"
REGISTRY_USER="${2:-}"

if ! [[ "$TAG" =~ ^[A-Za-z0-9_.-]{1,128}$ ]]; then
    echo "Invalid image tag: $TAG" >&2
    exit 1
fi

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="$APP_DIR/docker-compose.prod.yml"

export IMAGE_TAG="$TAG"
export GHCR_OWNER="${GHCR_OWNER:-jeslinjoyds}"

# Fixed project name, so every deployment updates the same containers.
compose() {
    docker compose -p faculty-portal -f "$COMPOSE_FILE" "$@"
}

# Log in only when a registry user is given and a token arrives on stdin.
if [[ -n "$REGISTRY_USER" && ! -t 0 ]]; then
    trap 'docker logout ghcr.io >/dev/null 2>&1 || true' EXIT
    docker login ghcr.io --username "$REGISTRY_USER" --password-stdin
fi

PREVIOUS_TAG="$(cat "$APP_DIR/current_tag" 2>/dev/null || echo none)"
echo "Deploying image tag: $TAG (currently running: $PREVIOUS_TAG)"

compose pull
# --wait: returns only when both containers report "healthy"; fails otherwise.
compose up -d --wait --wait-timeout 180 --remove-orphans
compose ps

if [[ "$PREVIOUS_TAG" != "$TAG" ]]; then
    echo "$PREVIOUS_TAG" > "$APP_DIR/previous_tag"
fi
echo "$TAG" > "$APP_DIR/current_tag"

# Remove only dangling (untagged) images; tagged older versions stay for rollback.
docker image prune -f >/dev/null

echo "Deployment of $TAG completed and healthy."
