#!/usr/bin/env bash
# Builds the image and runs all tests, eight at a time. Every test has containers and a network of its own.
#   tests/run.sh           IMAGE=name tests/run.sh tests an image that exists already
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -z "${IMAGE:-}" ]; then
  export IMAGE=tinfoil-cache:test
  docker build -q -t "$IMAGE" tinfoil_cache > /dev/null
fi
docker image inspect python:3.14-alpine > /dev/null 2>&1 || docker pull -q python:3.14-alpine > /dev/null
tests="$(python3 -m pytest --collect-only -q -p no:cacheprovider tests | grep '::')"
echo "$(wc -l <<< "$tests") tests"
xargs -P 8 -d '\n' -n 1 python3 -m pytest -q --no-header -p no:cacheprovider --tb=short <<< "$tests" > /tmp/tinfoil-cache-tests.$$ 2>&1 && failed=0 || failed=1
grep -E "^(FAILED|ERROR|E  )" /tmp/tinfoil-cache-tests.$$ || true
echo "passed: $(grep -c ' passed' /tmp/tinfoil-cache-tests.$$ || true)"
rm -f /tmp/tinfoil-cache-tests.$$
exit $failed
