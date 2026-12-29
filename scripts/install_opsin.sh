#!/usr/bin/env bash
set -euo pipefail

HOME_DIR="${RETROSYNTH_HOME:-$HOME/MolecularAI}"
OPSIN_VERSION="2.10.0"
OPSIN_DIR="$HOME_DIR/tools/opsin"
OPSIN_JAR="$OPSIN_DIR/opsin-cli-$OPSIN_VERSION-jar-with-dependencies.jar"
OPSIN_URL="https://github.com/dan2097/opsin/releases/download/opsin-$OPSIN_VERSION/opsin-cli-$OPSIN_VERSION-jar-with-dependencies.jar"
OPSIN_SHA256="300f6635384eb0971c5c9814cadd8de7f68c12d8e646650e1253a4056d8caf45"

command -v java >/dev/null || { echo "Java 8 or later is required for offline chemical-name conversion."; exit 1; }
command -v curl >/dev/null || { echo "curl is required to download OPSIN."; exit 1; }
command -v sha256sum >/dev/null || { echo "sha256sum is required to verify OPSIN."; exit 1; }

mkdir -p "$OPSIN_DIR"
if [ -f "$OPSIN_JAR" ] && printf '%s  %s\n' "$OPSIN_SHA256" "$OPSIN_JAR" | sha256sum --check --status; then
  echo "OPSIN $OPSIN_VERSION is already installed and verified at $OPSIN_JAR"
  exit 0
fi

TMP="$(mktemp "$OPSIN_DIR/opsin.XXXXXX")"
trap 'rm -f "$TMP"' EXIT
curl --fail --location --retry 3 --silent --show-error "$OPSIN_URL" --output "$TMP"
printf '%s  %s\n' "$OPSIN_SHA256" "$TMP" | sha256sum --check
chmod 0644 "$TMP"
mv "$TMP" "$OPSIN_JAR"
echo "Installed OPSIN $OPSIN_VERSION at $OPSIN_JAR"
