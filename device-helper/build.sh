#!/bin/sh
# Build app-icons.jar, by default into data/helper/. Needs a JDK and the Android
# SDK; ANDROID_JAR and D8 can point at the two pieces directly.
set -e
cd "$(dirname "$0")"
output=${1:-../data/helper/app-icons.jar}
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
[ -d "$sdk" ] || sdk=$HOME/Library/Android/sdk
platform=${ANDROID_JAR:-$sdk/platforms/android-35/android.jar}
d8=${D8:-$sdk/build-tools/35.0.0/d8}
classes=$(mktemp -d)
mkdir -p "$(dirname "$output")"
javac -source 8 -target 8 -Xlint:-options -cp "$platform" -d "$classes" AppIcons.java
$d8 --min-api 26 --lib "$platform" --output "$output" "$classes"/*.class
rm -rf "$classes"
