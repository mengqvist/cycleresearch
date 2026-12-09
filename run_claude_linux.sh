#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="cycleresearch-claude"
CONFIG_VOLUME="cycleresearch-claude-config"
CLAUDE_VERSION="${CLAUDE_VERSION:-2.1.340}"
MODE="${1:-run}"

echo "Building Claude Code image (${CLAUDE_VERSION})..."
docker build -f Dockerfile.claude --build-arg "CLAUDE_VERSION=$CLAUDE_VERSION" -t "$IMAGE_NAME" .

docker volume create "$CONFIG_VOLUME" >/dev/null

run_container() {
  docker run -it --rm \
    --user "$(id -u):$(id -g)" \
    --init \
    -e CLAUDE_CONFIG_DIR=/home/claude/.claude \
    -e UV_LINK_MODE=copy \
    -v "$PWD":/workspace \
    -v "$HOME/.claude.json":/home/claude/.claude.json \
    -v "$HOME/.claude":/home/claude/.claude \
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
    echo "Starting autonomous session..."
    run_container 'uv sync && exec claude --model opus --effort xhigh --dangerously-skip-permissions'
    ;;

  shell)
    run_container 'exec bash'
    ;;

  version)
    run_container 'exec claude --version'
    ;;

  *)
    echo "Usage: ./run_claude_linux.sh [login|run|shell|version]"
    exit 1
    ;;
esac
