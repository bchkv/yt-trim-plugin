#!/bin/zsh
set -eu
cd "$(dirname "$0")"
mkdir -p ../package
swiftc -swift-version 5 -target arm64-apple-macos15.2 -module-cache-path "${1:-../Modules}" -O Engine.swift main.swift -o ../package/yt-trim-host
codesign --force -s - ../package/yt-trim-host
codesign --verify --strict ../package/yt-trim-host
