FROM ghcr.io/home-assistant/base:3.24

RUN apk add --no-cache "nginx=~1.30"
COPY --chmod=0755 rootfs/run.sh /run.sh
COPY rootfs/etc /etc

CMD ["/run.sh"]

LABEL \
  org.opencontainers.image.title="Local Tinfoil Cache" \
  org.opencontainers.image.description="Keeps Tinfoil's icons, banners and screenshots at home" \
  org.opencontainers.image.source="https://github.com/Vecchete/ha-tinfoil-cache" \
  org.opencontainers.image.licenses="MIT"
