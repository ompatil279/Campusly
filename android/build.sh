#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
tools="${BUILD_TOOLS:-${ANDROID_HOME:-}/build-tools/35.0.0}"
sdk="${ANDROID_JAR:-${ANDROID_HOME:-}/platforms/android-35/android.jar}"
out="$PWD/build"
mkdir -p "$out/classes"
"$tools/aapt" package -f -M android/AndroidManifest.xml -S android/res -I "$sdk" -F "$out/app.zip"
if [ -n "${ECJ:-}" ]; then
 java -jar "$ECJ" -1.8 -bootclasspath "$sdk" -d "$out/classes" android/Main.java
else
 javac -source 8 -target 8 -bootclasspath "$sdk" -d "$out/classes" android/Main.java
fi
"$tools/d8" --min-api 26 --lib "$sdk" --output "$out" "$out"/classes/app/campusly/mobile/*.class
(cd "$out" && zip -q app.zip classes.dex)
"$tools/zipalign" -f 4 "$out/app.zip" "$out/aligned.apk"
if [ ! -e "$out/debug.jks" ]; then
 keytool -genkeypair -keystore "$out/debug.jks" -storepass android -keypass android -alias androiddebugkey -keyalg RSA -validity 365 -dname 'CN=Campusly Debug'
fi
"$tools/apksigner" sign --ks "$out/debug.jks" --ks-pass pass:android --out "$out/Campusly-debug.apk" "$out/aligned.apk"
"$tools/apksigner" verify --verbose "$out/Campusly-debug.apk"
"$tools/aapt" dump badging "$out/Campusly-debug.apk" | head -6
