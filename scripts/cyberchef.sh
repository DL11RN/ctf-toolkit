#!/usr/bin/env bash
# Apre CyberChef (offline) dal toolkit nel browser.
# CyberChef e' bundle in vendor/cyberchef/ (scaricato da ./scripts/get-cyberchef.sh).
# Uso: ./scripts/cyberchef.sh
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

HTML="$(ls -1 vendor/cyberchef/CyberChef_v*.html 2>/dev/null | sort -V | tail -n1 || true)"

if [ -z "${HTML:-}" ]; then
  echo "[!] CyberChef non trovato in vendor/cyberchef/." >&2
  echo "    Scaricalo con: ./scripts/get-cyberchef.sh" >&2
  exit 1
fi

echo "[*] Apro ${HTML}"
xdg-open "${HTML}" >/dev/null 2>&1 || {
  echo "[!] xdg-open non disponibile. Apri a mano nel browser:" >&2
  echo "    file://$(pwd)/${HTML}" >&2
}
