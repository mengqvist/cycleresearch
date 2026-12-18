#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="cycleresearch-claude"
# Claude Code's login, settings and session history live in this Docker volume,
# never in the host's ~/.claude. The agent runs with permissions skipped, so
# anything it can write is untrusted; a host-mounted ~/.claude would let it add
# hooks or settings that the host's own Claude Code later executes.
CONFIG_VOLUME="cycleresearch-claude-state"
CLAUDE_VERSION="${CLAUDE_VERSION:-2.1.340}"
# Model and effort for `run`. Edit the defaults here, or set them for one run.
# `opus` always means the latest Opus model.
CLAUDE_MODEL="${CLAUDE_MODEL:-opus}"
CLAUDE_EFFORT="${CLAUDE_EFFORT:-high}"
MODE="${1:-run}"

echo "Building Claude Code image (${CLAUDE_VERSION})..."
docker build -f Dockerfile.claude --build-arg "CLAUDE_VERSION=$CLAUDE_VERSION" -t "$IMAGE_NAME" .

docker volume create "$CONFIG_VOLUME" >/dev/null

# The session runs as your host uid:gid so files in the project stay yours. A new
# volume is populated from the image and owned by the image's claude user, whose
# uid differs (the node base image already uses 1000), so hand it to your uid.
docker run --rm \
  --user 0:0 \
  -v "$CONFIG_VOLUME":/home/claude/.claude \
  "$IMAGE_NAME" \
  chown -R "$(id -u):$(id -g)" /home/claude/.claude

# Session hardening. The agent never needs root, so drop every capability and
# block setuid programs (su, mount, ...) from raising privileges. The process limit
# counts threads, so keep it well above what a parallel numerical job uses.
# The root filesystem stays writable: the container is removed after each session,
# and Claude Code and uv write to the home folder and /tmp.
SESSION_FLAGS=(
  --cap-drop=ALL
  --security-opt=no-new-privileges:true
  --pids-limit "${PIDS_LIMIT:-4096}"
)
# Optional resource limits. Leave unset to use Docker defaults.
if [[ -n "${MEMORY_LIMIT:-}" ]]; then
  SESSION_FLAGS+=(--memory "$MEMORY_LIMIT")
fi
if [[ -n "${CPU_LIMIT:-}" ]]; then
  SESSION_FLAGS+=(--cpus "$CPU_LIMIT")
fi

run_container() {
  docker run -it --rm \
    --user "$(id -u):$(id -g)" \
    --init \
    "${SESSION_FLAGS[@]}" \
    -e CLAUDE_CONFIG_DIR=/home/claude/.claude \
    -e UV_LINK_MODE=copy \
    -v "$PWD":/workspace \
    -v "$CONFIG_VOLUME":/home/claude/.claude \
    -w /workspace \
    "$IMAGE_NAME" \
    bash -c "$1"
}

case "$MODE" in
  login)
    echo "Starting Claude login..."
    run_container 'exec claude'
    ;;

  run)
    echo "Starting autonomous session (model ${CLAUDE_MODEL}, effort ${CLAUDE_EFFORT})..."
    run_container "uv sync && exec claude --model $(printf '%q' "$CLAUDE_MODEL") --effort $(printf '%q' "$CLAUDE_EFFORT") --dangerously-skip-permissions"
    ;;

  shell)
    run_container 'exec bash'
    ;;

  version)
    run_container 'exec claude --version'
    ;;

  *)
    echo "Usage: ./run_claude_linux.sh [login|run|shell|version]"
    echo "Optional: CLAUDE_MODEL (default opus), CLAUDE_EFFORT (default high), CLAUDE_VERSION"
    echo "          PIDS_LIMIT (default 4096), MEMORY_LIMIT (e.g. 16g), CPU_LIMIT (e.g. 8)"
    exit 1
    ;;
esac
