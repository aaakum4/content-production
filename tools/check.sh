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
  pass "FFmpeg $(ffmpeg -version | head -n 1 | cut -d' ' -f3), encodes H.264 video"
else
  fail "FFmpeg with H.264 support is needed"
fi

# Runs a short Python test of a package, then compares the installed version
# with the one pinned in tools/requirements.txt.
check_package() {
  label="$1" package="$2" test_code="$3"
  if [ -z "$python" ]; then
    fail "$label needs Python"
  elif result="$("$python" - "$package" "$test_code" 2>"$work/error.txt" <<'PY'
import re
import sys
from importlib.metadata import version

package, test_code = sys.argv[1:]
exec(test_code)
installed = version(package)
with open("tools/requirements.txt", encoding="utf-8") as file:
    pinned = re.search(rf"^{re.escape(package)}==(\S+)", file.read(), re.M)
if not pinned:
    sys.exit(f"{package} is not pinned in tools/requirements.txt")
# "2.16.0+cpu" is the CPU build of 2.16.0.
if installed.split("+")[0] != pinned[1]:
    sys.exit(f"version {installed} is installed, but {pinned[1]} is expected")
print(installed)
PY
  )"; then
    pass "$label $result"
  else
    fail "$label: $(tail -n 1 "$work/error.txt")"
  fi
}

check_package "PyTorch" torch \
  'import torch; assert torch.ones(2, 2).sum().item() == 4, "calculation failed"'
check_package "Whisper" openai-whisper \
  'import whisper; assert whisper.available_models(), "no models listed"'
check_package "Edge TTS" edge-tts \
  'import edge_tts; edge_tts.Communicate("Test")'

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
