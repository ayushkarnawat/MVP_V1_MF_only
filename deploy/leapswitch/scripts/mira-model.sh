#!/bin/sh
# Mira's own model needs about 4 GB, so it sleeps while the heavy morning jobs run (05:30 to 07:00 IST).
# Usage: mira-model.sh start|stop
# Without the model file there is nothing to start: Mira then answers without it, and this is not an error.
set -u
cd "$(dirname "$0")/.." || exit 1
models=${MIRA_MODELS_DIR:-/srv/data/mira-models}
case "${1:-}" in
stop)
	docker compose --profile mira stop mira-llm
	;;
start)
	if [ ! -s "$models/mira.gguf" ]; then
		echo "mira-model: no model file, nothing to start"
		exit 0
	fi
	docker compose --profile mira up -d --wait mira-llm
	;;
*)
	echo "usage: mira-model.sh start|stop" >&2
	exit 2
	;;
esac
