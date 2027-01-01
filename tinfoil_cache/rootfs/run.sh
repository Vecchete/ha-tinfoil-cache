#!/usr/bin/env bash
# Writes the DNS servers of the options into nginx's settings, makes the folders, then becomes nginx.
set -euo pipefail

servers="$(jq -r '[.dns_servers[]?] | join(" ")' /data/options.json 2>/dev/null || true)"
if [[ ! "$servers" =~ ^[][0-9a-fA-F.:\ ]+$ ]]; then
  [ -z "$servers" ] || echo "dns_servers holds something that is not an IP address, so 1.1.1.1 and 9.9.9.9 are used"
  servers="1.1.1.1 9.9.9.9"
fi
sed "s|@DNS_SERVERS@|$servers|" /etc/nginx/nginx.conf.in > /etc/nginx/nginx.conf

mkdir -p /data/pictures /data/incoming
# What a stop left behind in the middle of a download
find /data/incoming -type f -delete
# Pictures that somebody copied in belong to another user, and nginx could not add to their folders
find /data/pictures /data/incoming ! -user nginx -exec chown nginx:nginx {} +

echo "Local Tinfoil Cache asks $servers for the address of img.tinfoil.io"
(echo "$(find /data/pictures -type f | wc -l) pictures in the cache") &

exec nginx -g "daemon off;"
