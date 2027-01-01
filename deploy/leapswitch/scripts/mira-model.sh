#!/bin/sh
# Mira's own model needs about 4 GB, so it sleeps while the heavy morning jobs run (05:30 to 07:00 IST).
# Usage: mira-model.sh start|stop
# Without the model file there is nothing to start: Mira then answers without it, and this is not an error.
set -u
cd "$(dirname "$0")/.." || exit 1
case "${1:-}" in
stop)
	docker compose --profile mira stop mira-llm
	;;
start)
	# An older Docker Compose cannot print its settings: then the shell's value, or the line in .env.
	if compose_environment=$(docker compose config --environment 2>/dev/null); then
		models=$(printf '%s\n' "$compose_environment" | sed -n 's/^MIRA_MODELS_DIR=//p')
	else
		models=${MIRA_MODELS_DIR:-$(sed -n 's/^MIRA_MODELS_DIR=//p' .env 2>/dev/null | tail -n 1 | tr -d "\"'")}
	fi
	models=${models:-/srv/data/mira-models}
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
