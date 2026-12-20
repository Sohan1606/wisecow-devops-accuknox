FROM debian:13.8-slim AS runtime

# Install only the runtime tools required by the unchanged upstream app.
# Debian's fortune package is named fortune-mod; cowsay/fortune binaries live in /usr/games.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       fortune-mod fortunes-min cowsay bash netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

ENV PATH="/usr/games:${PATH}"
WORKDIR /app
COPY wisecow.sh /app/wisecow.sh
# Wisecow creates its FIFO and response file in the working directory at runtime.
RUN chmod +x /app/wisecow.sh && chown -R 65534:65534 /app
USER 65534:65534
EXPOSE 4499
# Check the listening socket using Bash's /dev/tcp; no extra wget/curl package is added.
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD ["bash", "-c", "</dev/tcp/127.0.0.1/4499"]
ENTRYPOINT ["/bin/bash", "wisecow.sh"]
