#!/bin/bash
# Run pnpm build first. Requires JDK 17 and Android SDK 35.
set -euo pipefail
cd "$(dirname "$0")/.."
sdk=${ANDROID_HOME:-$HOME/Library/Android/sdk}
export PATH="$JAVA_HOME/bin:$sdk/build-tools/35.0.0:$PATH"
jar="$sdk/platforms/android-35/android.jar"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/classes" "$tmp/assets" releases
manifest=android/AndroidManifest.xml
version=$(sed -n 's/.*android:versionName="\([^"]*\)".*/\1/p' "$manifest")
case "${1:-landscape}" in
  portrait)
    # Keep the preview install and its WebView storage separate from landscape.
    sed -e 's/package="com.summercards.maidshooter"/package="com.summercards.maidshooter.portrait"/' \
        -e 's/android:label="女仆射击"/android:label="女仆射击·竖屏"/' \
        -e 's/android:screenOrientation="sensorLandscape"/android:screenOrientation="portrait"/' \
        "$manifest" > "$tmp/AndroidManifest.xml"
    manifest="$tmp/AndroidManifest.xml"
    apk="releases/女仆射击-竖屏-$version.apk"
    ;;
  landscape) apk="releases/女仆射击-$version.apk" ;;
  *) echo "Usage: bash android/build.sh [portrait|landscape]" >&2; exit 2 ;;
esac
cp -R dist/{index.html,mark.svg,assets,fonts,street,riders,horde,audio,licenses.txt} "$tmp/assets/"
aapt2 compile --dir android/res -o "$tmp/icons.zip"
aapt2 link -I "$jar" --manifest "$manifest" -o "$tmp/base.apk" "$tmp/icons.zip"
javac -encoding UTF-8 -source 8 -target 8 -bootclasspath "$jar" -d "$tmp/classes" android/Game.java
d8 --min-api 26 --lib "$jar" --output "$tmp" "$tmp"/classes/com/summercards/maidshooter/*.class
(cd "$tmp" && zip -q -0 -r base.apk classes.dex assets)
zipalign -f 4 "$tmp/base.apk" "$tmp/ready.apk"
keys="$HOME/.android/maid-shooter"
mkdir -p "$keys"
chmod 700 "$keys"
if [[ ! -f "$keys/game.p12" ]]; then
 (umask 077; openssl rand -hex 24 > "$keys/pass")
 keytool -genkeypair -alias game -keyalg RSA -keysize 3072 -validity 10000 -keystore "$keys/game.p12" -storepass:file "$keys/pass" -dname "CN=Maid Shooter"
fi
apksigner sign --ks "$keys/game.p12" --ks-pass "file:$keys/pass" --out "$apk" "$tmp/ready.apk"
apksigner verify --verbose "$apk"
zipalign -c 4 "$apk"
ls -lh "$apk"
