#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -f "$tmp/en.wav" "$tmp/es.wav" "$tmp/en16.wav" "$tmp/es16.wav"; rmdir "$tmp"' EXIT
docker run --rm -v "$tmp:/out" python:3.13-slim sh -ec '
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -qq -y espeak-ng >/dev/null
  espeak-ng -v en-us -w /out/en.wav "Turn on the bedroom lights"
  espeak-ng -v es -w /out/es.wav "Apaga las luces del dormitorio"
'
for lang in en es; do
  afconvert -f WAVE -d LEI16@16000 "$tmp/$lang.wav" "$tmp/${lang}16.wav"
  docker compose exec -T bridge python -B check.py "$lang" < "$tmp/${lang}16.wav"
done
