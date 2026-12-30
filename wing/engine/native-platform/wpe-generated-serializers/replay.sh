#!/usr/bin/env bash
# Host-side generation only, WPE 2.54.5 / Skia CPU profile.
set -euo pipefail
if [ "$#" != 4 ]; then
    echo "Usage: $0 WEBKIT_SOURCE_ROOT RUBY_EXECUTABLE GPERF_EXECUTABLE OUTPUT_DIR" >&2
    exit 2
fi
root=$(realpath "$1"); ruby=$(realpath "$2"); gperf=$(realpath "$3"); out=$(realpath -m "$4")
here=$(cd "$(dirname "$0")" && pwd)
s="$root/Source"
test -x "$ruby"
test -x "$gperf"
mkdir -p "$out/generated" "$out/preferences" "$out/settings" "$out/http"
if [ -n "$(find "$out" -type f -print -quit)" ]; then
    echo "Output directory must be empty" >&2
    exit 2
fi
export LC_ALL=C
args=()
for f in SharedPreferencesForWebProcess.h SharedPreferencesForWebProcess.cpp SharedPreferencesForWebProcess.serialization.in WebPageUpdatePreferences.cpp WebPreferencesDefinitions.h WebPreferencesFeatures.cpp WebPreferencesGetterSetters.cpp WebPreferencesKeys.cpp WebPreferencesKeys.h WebPreferencesStoreDefaultsMap.cpp; do
    args+=(--template "$s/WebKit/Scripts/PreferencesTemplates/$f.erb")
done
"$ruby" "$s/WTF/Scripts/GeneratePreferences.rb" --frontend WebKit --outputDir "$out/preferences" "${args[@]}" "$s/WTF/Scripts/Preferences/UnifiedWebPreferences.yaml"
args=()
for f in InternalSettingsGenerated.cpp InternalSettingsGenerated.idl InternalSettingsGenerated.h Settings.cpp Settings.h; do
    args+=(--template "$s/WebCore/Scripts/SettingsTemplates/$f.erb")
done
"$ruby" "$s/WebCore/Scripts/GenerateSettings.rb" --outputDir "$out/settings" "${args[@]}" "$s/WTF/Scripts/Preferences/UnifiedWebPreferences.yaml" "$s/WebCore/page/Settings.yaml"
(
    cd "$out/http"
    GPERF="$gperf" python3 "$s/WebCore/platform/network/create-http-header-name-table" "$s/WebCore/platform/network/HTTPHeaderNames.in" "$gperf"
)
cp "$out/http/HTTPHeaderNames.serialization.in" "$out/preferences/SharedPreferencesForWebProcess.serialization.in" "$out/generated/"
for kind in Document FrameTree; do
    python3 "$s/WebCore/Scripts/generate-process-sync-data.py" "$kind" "$s/WebCore/page/${kind}SyncData.in" "$out/generated"
done
python3 "$here/generate-serializers.py" "$root" "$out/generated" "$out/serializers"
(cd "$out" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
