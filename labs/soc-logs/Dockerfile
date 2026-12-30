FROM alpine:3.20
RUN apk add --no-cache busybox-extras
COPY gen.sh /usr/local/bin/gen.sh
RUN chmod +x /usr/local/bin/gen.sh && mkdir -p /var/log && /usr/local/bin/gen.sh
CMD ["sleep", "infinity"]
