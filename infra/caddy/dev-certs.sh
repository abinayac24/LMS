#!/bin/sh
# Development TLS certificate for the local Caddy gateway.
#
# Why this exists: browsers that open https://<ip-address> send no SNI, and behind Docker Desktop
# Caddy cannot match the connection to a per-address certificate, so the handshake fails. One
# certificate that lists EVERY hostname and IP as a SAN fixes that.
#
# The leaf is signed by Caddy's own local CA root (stored in the caddy_data volume; created here
# only if Caddy has not made it yet). The CA private key never leaves the Docker volume; only the
# PUBLIC root is exported to /export/root.crt. Safe to re-run: it only reissues the leaf when the
# host list changed or it expires within 30 days.
set -eu

HOSTS="${LOCAL_TLS_HOSTS:-localhost,127.0.0.1,::1,172.22.32.1,192.168.24.119,caddy}"
PKI=/data/caddy/pki/authorities/local
OUT=/data/dev-tls
mkdir -p "$PKI" "$OUT"

if [ ! -f "$PKI/root.crt" ] || [ ! -f "$PKI/root.key" ]; then
  echo "dev-certs: creating the local CA root (first run)"
  openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$PKI/root.key"
  openssl req -x509 -new -key "$PKI/root.key" -sha256 -days 3650 \
    -subj "/CN=Caddy Local Authority - AgnoHire LMS Root" \
    -addext "basicConstraints=critical,CA:TRUE,pathlen:1" \
    -addext "keyUsage=critical,keyCertSign,cRLSign" -out "$PKI/root.crt"
  chmod 600 "$PKI/root.key"
fi

if [ -f "$OUT/cert.pem" ] && [ -f "$OUT/key.pem" ] && [ "$(cat "$OUT/hosts.txt" 2>/dev/null)" = "$HOSTS" ] \
   && openssl x509 -checkend 2592000 -noout -in "$OUT/cert.pem" >/dev/null 2>&1; then
  echo "dev-certs: existing certificate is current for: $HOSTS"
else
  echo "dev-certs: issuing certificate for: $HOSTS"
  SAN=""
  OLDIFS="$IFS"; IFS=','
  for h in $HOSTS; do
    case "$h" in
      *[!0-9.:a-fA-F]*|"") kind=DNS ;;                     # contains a non-address character
      *) if echo "$h" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$|:'; then kind=IP; else kind=DNS; fi ;;
    esac
    SAN="${SAN:+$SAN,}$kind:$h"
  done
  IFS="$OLDIFS"
  first="${HOSTS%%,*}"
  openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$OUT/key.pem"
  openssl req -new -key "$OUT/key.pem" -subj "/CN=$first" -out /tmp/leaf.csr
  printf 'basicConstraints=CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nsubjectAltName=%s\n' "$SAN" > /tmp/leaf.ext
  openssl x509 -req -in /tmp/leaf.csr -CA "$PKI/root.crt" -CAkey "$PKI/root.key" -CAcreateserial \
    -CAserial /tmp/root.srl -days 365 -sha256 -extfile /tmp/leaf.ext -out "$OUT/cert.pem"
  chmod 600 "$OUT/key.pem"
  echo "$HOSTS" > "$OUT/hosts.txt"
fi

if [ -d /export ]; then
  cp "$PKI/root.crt" /export/root.crt   # public certificate only
  echo "dev-certs: public root CA exported to infra/caddy/root.crt"
fi
