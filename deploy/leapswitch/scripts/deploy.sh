#!/bin/sh
# Builds the backend image (only when backend/ changed), the frontend static
# bundle, and (re)starts the stack. Run from the VM, inside this repo
# checkout, after .env is in place.
#
#   deploy.sh                    smart: rebuilds the backend only if backend/
#                                differs from the last deployed commit
#   deploy.sh --rebuild-backend  rebuild the backend image regardless
#   deploy.sh --force            carry on past the low-disk warning without
#                                asking (needed when there is no terminal)
#
# The frontend has no Dockerfile/service of its own -- caddy serves its
# static build output directly (see Caddyfile), so building it is a one-off
# step here rather than a long-running container.
#
# The worker runs the SAME image as the backend (docker-compose.yml), so one
# build serves both. Order matters: the backend image is built BEFORE the new
# frontend goes live, so a failed build changes nothing the testers can see.
# The image running right before a rebuild is tagged :previous so a bad deploy
# can be undone with rollback.sh without a rebuild.
set -eu
cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
. ./scripts/lib-deploy.sh

for arg in "$@"; do
	case "$arg" in
		--force) FORCE=1 ;;
		--rebuild-backend) REBUILD_BACKEND=1 ;;
		*) echo "unknown option: $arg"; exit 1 ;;
	esac
done

# shellcheck disable=SC1091
. ./.env

if backend_needs_build; then
	build=1
	echo "backend: building ($REASON)"
	check_free_space 10 "a backend rebuild"
else
	build=0
	echo "backend: skipping the rebuild ($REASON)"
	check_free_space 1 "a frontend-only deploy"
fi

if [ "$build" = 1 ]; then
	latest_id=$(docker image inspect -f '{{.Id}}' leapswitch-backend:latest 2>/dev/null || true)
	running_id=$(running_backend_image)
	# :previous must be the image that was RUNNING, not whatever :latest says (see running_backend_image).
	old_id=${running_id:-$latest_id}
	if [ -n "$running_id" ] && [ -n "$latest_id" ] && [ "$running_id" != "$latest_id" ]; then
		echo "NOTE: leapswitch-backend:latest ($latest_id) is not the image the backend is running ($running_id):"
		echo "      something was built before this deploy. :previous will be the RUNNING image."
	elif [ -z "$running_id" ]; then
		echo "NOTE: no running backend container found; :previous will be taken from :latest ($latest_id)."
	fi
	if ! docker compose build backend; then
		echo "backend build FAILED; the frontend and the running containers were not touched."
		# A failed build can leave :latest on a half-unpacked image, which cron jobs and
		# `docker compose run` would then use. Point it back at what was running.
		if [ -n "$old_id" ]; then
			docker tag "$old_id" leapswitch-backend:latest
			echo "leapswitch-backend:latest restored to the previously running image."
		fi
		exit 1
	fi
	# The old image can already be gone after the build (seen twice on 3 Nov 2026: "No such image"). Do not stop the
	# deploy for that, but say plainly that :previous was NOT moved, so nobody trusts it as the image just replaced.
	new_id=$(docker image inspect -f '{{.Id}}' leapswitch-backend:latest 2>/dev/null || true)
	if [ -n "$old_id" ] && [ "$old_id" = "$new_id" ]; then
		# Same image as before (a cached rebuild, or no running container and :latest pre-built): moving
		# :previous now would overwrite the real previous image with the current one.
		echo "NOTE: the build produced the image already in use ($old_id); leapswitch-backend:previous left as it was."
	elif [ -n "$old_id" ]; then
		if docker image inspect "$old_id" >/dev/null 2>&1; then
			docker tag "$old_id" leapswitch-backend:previous
			echo "leapswitch-backend:previous -> $old_id"
		else
			echo "WARNING: the image that was running ($old_id) no longer exists; leapswitch-backend:previous was NOT updated."
		fi
	fi
fi

# The snapshot script creates its destination directory and honors its override.
sh ./scripts/snapshot-crontab.sh
# Apply the release's migrations before this deploy step. Fail before replacing
# the frontend if the new registry schema is not ready.
docker compose run --rm -T backend python - <<'PY'
from app.main import _initialize_admin_registry
_initialize_admin_registry()
PY

# Vite bakes VITE_* vars into the static bundle at build time, not runtime --
# they must be passed into this one-off build container explicitly.
docker run --rm \
	-e "VITE_API_BASE_URL=https://${LS_API_DOMAIN}" \
	-e "VITE_GOOGLE_OAUTH_CLIENT_ID=${GOOGLE_OAUTH_CLIENT_ID}" \
	-v "$(pwd)/../../frontend:/app" -w /app node:20-alpine sh -c \
	"npm ci && npm run build && npm run build:admin"
# build:admin writes frontend/dist-admin (vite.admin.config.ts), which caddy serves through
# ADMIN_FRONTEND_DIST (docker-compose.yml); point that at THIS checkout's frontend/dist-admin.

docker compose up -d

if [ "$build" = 1 ]; then
	record_backend_commit
	# Only dangling images and old build layers: never volumes, containers or tagged
	# images. Keeps the newest 3 GB of cache so a later rebuild is still quick.
	docker image prune -f || echo "note: image prune failed (harmless)"
	docker builder prune --keep-storage 3GB -f ||
		echo "note: builder prune failed (check 'docker builder prune --help' for the flag name)"
fi
