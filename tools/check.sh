#!/usr/bin/env bash
# Checks that every production tool is installed and working.
# Runs on GitHub Actions; also works on macOS, Linux and Git Bash.
# Exits with an error if a required check fails. Warnings do not fail it.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

failed=0
pass() { printf '  PASS  %s\n' "$1"; }
warn() { printf '  WARN  %s\n' "$1"; }
fail() { printf '  FAIL  %s\n' "$1"; failed=1; }

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

echo "Required tools"

if command -v node >/dev/null && node -e '
  const [a, b] = process.versions.node.split(".").map(Number);
  process.exit(a > 22 || (a === 22 && b >= 19) ? 0 : 1)'; then
  pass "Node.js $(node --version)"
else
  fail "Node.js 22.19 or newer is needed"
fi

python=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null &&
    "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    python="$candidate"
    break
  fi
done
if [ -n "$python" ]; then
  pass "$("$python" --version)"
else
  fail "Python 3.10 or newer is needed"
fi

if command -v ffprobe >/dev/null &&
  ffmpeg -loglevel error -f lavfi -i testsrc=size=320x240:rate=30:duration=1 \
    -c:v libx264 -pix_fmt yuv420p "$work/test.mp4" 2>/dev/null &&
  ffprobe -v error "$work/test.mp4"; then
  pass "FFmpeg can encode H.264 video"
else
  fail "FFmpeg with H.264 support is needed"
fi

if [ -n "$python" ] && "$python" -c 'import whisper' 2>/dev/null; then
  pass "Whisper loads"
else
  fail "Whisper (openai-whisper) is missing or broken"
fi

if [ -n "$python" ] && "$python" -c 'import edge_tts' 2>/dev/null; then
  pass "Edge TTS loads"
else
  fail "Edge TTS (edge-tts) is missing or broken"
fi

hyperframes="node_modules/.bin/hyperframes"
if version="$("$hyperframes" --version 2>/dev/null)"; then
  pass "HyperFrames $version"
  if "$hyperframes" doctor >"$work/doctor.txt" 2>&1; then
    pass "HyperFrames doctor, including Chrome"
  else
    fail "HyperFrames doctor found a problem:"
    cat "$work/doctor.txt"
  fi
else
  fail "HyperFrames is missing (npm ci installs it)"
fi

echo "Optional services"

# Edge TTS uses an unofficial online service, so an outage is only a warning.
if [ -n "$python" ] && "$python" -m edge_tts --text "Test" \
  --write-media "$work/test.mp3" >/dev/null 2>&1 && [ -s "$work/test.mp3" ]; then
  pass "Edge TTS service responds"
else
  warn "Edge TTS service did not respond; use a recorded voice for now"
fi

if [ "$failed" -ne 0 ]; then
  echo "Environment check FAILED"
  exit 1
fi
echo "Environment check passed"
