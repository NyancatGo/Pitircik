#!/usr/bin/env bash
# "apk-son" ön sürümünü yerinde yeniler: önce yeni dosya yüklenir, sonra eskisi silinir.
# Sürüm silinip yeniden açılmaz; bir adım yarım kalsa da indirme bağlantısı çalışır.
# Kullanım: apk-son.sh <etiket> <apk> <başlık>   (GH_REPO ya da GITHUB_REPOSITORY, GITHUB_SHA ve GH_TOKEN gerekir)
set -euo pipefail
ETIKET=$1 APK=$2 BASLIK=$3
export GH_REPO=${GH_REPO:-$GITHUB_REPOSITORY}
NOT="Newest Android app, built automatically from the main branch (Android 7+, ARM64). Open this page on your phone and tap **Pitircik.apk**. No robot? Choose *Örnek modu dene* (demo mode).

main dalındaki son hâlden otomatik derlenen uygulama. Telefonda **Pitircik.apk** dosyasına dokun. Robotun yoksa **Örnek modu dene** ile gezebilirsin."

[ -f "$APK.sha256" ] || sha256sum "$APK" > "$APK.sha256"
cp "$APK" Pitircik.apk
gh release view "$ETIKET" >/dev/null 2>&1 \
  || gh release create "$ETIKET" --prerelease --target "$GITHUB_SHA" --title "$BASLIK" --notes "$NOT"
gh release upload "$ETIKET" "$APK" "$APK.sha256" Pitircik.apk --clobber
gh release view "$ETIKET" --json assets --jq '.assets[].name' | while read -r AD; do
  case "$AD" in
    "$(basename "$APK")" | "$(basename "$APK").sha256" | Pitircik.apk) ;;
    *) gh release delete-asset "$ETIKET" "$AD" -y ;;
  esac
done
gh api -X PATCH "repos/$GH_REPO/git/refs/tags/$ETIKET" -f sha="$GITHUB_SHA" -F force=true --silent
gh release edit "$ETIKET" --prerelease --title "$BASLIK" --notes "$NOT"
