#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="${IMAGE_NAME:-cycleresearch-codex}"
CONFIG_VOLUME="${CONFIG_VOLUME:-cycleresearch-codex-config}"
CODEX_VERSION="${CODEX_VERSION:-0.179.0}"
# Model and reasoning effort for `run`. Edit the defaults here, or set them for
# one run. An empty value leaves the choice to Codex.
CODEX_MODEL="${CODEX_MODEL-gpt-6.3-astra}"
CODEX_REASONING_EFFORT="${CODEX_REASONING_EFFORT-high}"
MODE="${1:-run}"

NPM_PREFIX="/home/agent/.codex/npm-global"
NPM_CACHE="/home/agent/.codex/npm-cache"
CONTAINER_PATH="/usr/local/sbin:/usr/local/bin:${NPM_PREFIX}/bin:/usr/sbin:/usr/bin:/sbin:/bin"

build_image() {
  echo "Building Docker image..."
  docker build \
    -f Dockerfile.codex \
    --build-arg "CODEX_VERSION=$CODEX_VERSION" \
    -t "$IMAGE_NAME" \
    .
}

# Session hardening. The agent never needs root, so drop every capability and
# block setuid programs (su, mount, ...) from raising privileges. The process limit
# counts threads, so keep it well above what a parallel numerical job uses.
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
    --init \
    "${SESSION_FLAGS[@]}" \
    -e HOME=/home/agent \
    -e CODEX_HOME=/home/agent/.codex \
    -e XDG_CACHE_HOME=/home/agent/.cache \
    -e UV_CACHE_DIR=/home/agent/.cache/uv \
    -e UV_LINK_MODE=copy \
    -e NPM_CONFIG_PREFIX="$NPM_PREFIX" \
    -e NPM_CONFIG_CACHE="$NPM_CACHE" \
    -e PATH="$CONTAINER_PATH" \
    -v "$PWD":/workspace \
    -v "$CONFIG_VOLUME":/home/agent/.codex \
    -w /workspace \
    "$IMAGE_NAME" \
    bash -c "$1"
}

run_container_with_login_port() {
  docker run -it --rm \
    --init \
    "${SESSION_FLAGS[@]}" \
    -p 127.0.0.1:1455:1455 \
    -e HOME=/home/agent \
    -e CODEX_HOME=/home/agent/.codex \
    -e XDG_CACHE_HOME=/home/agent/.cache \
    -e UV_CACHE_DIR=/home/agent/.cache/uv \
    -e UV_LINK_MODE=copy \
    -e NPM_CONFIG_PREFIX="$NPM_PREFIX" \
    -e NPM_CONFIG_CACHE="$NPM_CACHE" \
    -e PATH="$CONTAINER_PATH" \
    -v "$PWD":/workspace \
    -v "$CONFIG_VOLUME":/home/agent/.codex \
    -w /workspace \
    "$IMAGE_NAME" \
    bash -lc "$1"
}

build_image
docker volume create "$CONFIG_VOLUME" >/dev/null

case "$MODE" in
  login)
    echo "Starting Codex device login..."
    run_container 'exec codex login --device-auth'
    ;;

  login-browser)
    echo "Starting Codex browser login with localhost:1455 exposed..."
    run_container_with_login_port 'exec codex login'
    ;;

  status)
    run_container 'exec codex login status'
    ;;

  version)
    run_container 'exec codex --version'
    ;;

  run)
    CODEX_ARGS=(
      -C /workspace
      --ask-for-approval never
      --sandbox danger-full-access
      --config 'projects={"/workspace"={trust_level="trusted"}}'
    )
    if [[ -n "$CODEX_MODEL" ]]; then
      CODEX_ARGS+=(--model "$CODEX_MODEL")
    fi
    if [[ -n "$CODEX_REASONING_EFFORT" ]]; then
      CODEX_ARGS+=(--config "model_reasoning_effort=\"${CODEX_REASONING_EFFORT}\"")
    fi
    echo "Starting autonomous Codex session (model ${CODEX_MODEL:-Codex default})..."
    # printf %q quotes each argument so the container's bash receives it unchanged.
    run_container "uv sync && exec codex $(printf '%q ' "${CODEX_ARGS[@]}")"
    ;;

  shell)
    run_container 'exec bash'
    ;;

  *)
    echo "Usage: ./run_codex_mac.sh [login|login-browser|status|version|run|shell]"
    echo "Optional: CODEX_MODEL (default gpt-6.3-astra), CODEX_REASONING_EFFORT (default high), CODEX_VERSION"
    echo "          PIDS_LIMIT (default 4096), MEMORY_LIMIT (e.g. 16g), CPU_LIMIT (e.g. 8)"
    exit 1
    ;;
esac
