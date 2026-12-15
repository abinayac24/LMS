#!/bin/bash
# usage: wv.sh <key> <modules csv>   -> builds only those modules into a scratch work dir and verifies them in Chrome
cd "$(dirname "$0")/.." || exit 1
W=/c/Users/AST/AppData/Local/Temp/claude/s/992030308846/scratchpad/w
export WEB_VERIFY_CACHE=$W/cdn
rm -rf "$W/t-$1"
WEB_MODULES=$2 python tools/web_gen.py courses/$1 --work "$W/t-$1" | tail -1 && node tools/web_verify.mjs "$W/t-$1/verify" 2>&1 | tail -${3:-25}
