#!/bin/zsh
set -eu
cd "$(dirname "$0")"
./native/build.sh
/usr/bin/python3 -I pack.py
/usr/bin/python3 -I tests/installer_test.py
/usr/bin/python3 -I tests/manifest_test.py
/usr/bin/python3 -I tests/feed_test.py
/usr/bin/python3 -I release.py
