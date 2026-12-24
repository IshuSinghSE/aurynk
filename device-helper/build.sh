#!/bin/sh
# Rebuild data/helper/app-icons.jar. Needs a JDK and the Android SDK.
set -e
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
[ -d "$sdk" ] || sdk=$HOME/Library/Android/sdk
platform=$sdk/platforms/android-35/android.jar
d8=$sdk/build-tools/35.0.0/d8
out=$(mktemp -d)
javac -source 8 -target 8 -Xlint:-options -cp "$platform" -d "$out" AppIcons.java
"$d8" --min-api 26 --lib "$platform" --output ../data/helper/app-icons.jar "$out"/*.class
rm -rf "$out"
