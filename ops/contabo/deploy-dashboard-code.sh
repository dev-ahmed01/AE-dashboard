#!/usr/bin/env bash
# Install a reviewed copy root-owned, never grant CI a general shell.
set -Eeuo pipefail
[[ $# -eq 0 ]] || exit 2
[[ $EUID -eq 0 ]] || exit 2
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
unset DOCKER_HOST DOCKER_CONTEXT COMPOSE_FILE COMPOSE_PROJECT_NAME
readonly repo=/opt/apps/AE-dashboard
exec 9>/run/lock/accom-dashboard-deploy.lock
flock -w 120 9
g(){ runuser -u deploy -- git -C "$repo" "$@"; }
[[ "$(g symbolic-ref --short HEAD)" == main && -z "$(g status --porcelain)" ]] || { echo 'STOP: dashboard checkout must be clean and on main'; exit 1; }
g fetch origin main
# Database schema changes always require a separate approved backup/migration window.
if [[ -n "$(g diff --name-only HEAD origin/main -- apps/api/alembic apps/api/alembic.ini compose.production.yaml)" ]]; then
 echo 'STOP: schema or production topology changed; use manual backup and migration runbook'; exit 1
fi
g merge --ff-only origin/main
cd "$repo"
dc=(docker compose --env-file .env.production -f compose.production.yaml)
bash ops/contabo/preflight.sh
old_api="$(docker inspect accom-emlen-production-api-1 --format '{{.Image}}')"
old_web="$(docker inspect accom-emlen-production-web-1 --format '{{.Image}}')"
"${dc[@]}" build api web
revision="$("${dc[@]}" exec -T db psql -U accom -d accom -Atc 'SELECT version_num FROM alembic_version;')"
heads="$("${dc[@]}" run --rm --no-deps api alembic heads)"
[[ "$heads" == "$revision (head)" ]] || { echo 'STOP: database revision does not match built API'; exit 1; }
if ! "${dc[@]}" up -d --no-deps --no-build --wait --wait-timeout 180 api web ||
   ! docker exec emlen-central-ingress-caddy-1 wget -qO- http://ae-prod-web:8080/api/health/ready; then
 echo 'Release failed; restoring prior application images (database unchanged).'
 docker tag "$old_api" accom-emlen-production-api:latest
 docker tag "$old_web" accom-emlen-production-web:latest
 "${dc[@]}" up -d --no-deps --no-build --wait --wait-timeout 180 api web
 exit 1
fi
"${dc[@]}" ps
echo "SUCCESS: dashboard release $(g rev-parse HEAD), database revision $revision"
