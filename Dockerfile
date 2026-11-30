FROM python:3.12-slim

WORKDIR /app
RUN pip install --no-cache-dir oci && \
    python3 -c 'import urllib.request, hashlib; \
    data = urllib.request.urlopen("https://raw.githubusercontent.com/lucasforster1108-boop/oracle-snatch/e15c95c49cc6a7f9d8b3f266e97532927956efbd/snatch.py").read(); \
    assert hashlib.sha256(data).hexdigest() == "679b1b80e58ea632a760c26c853badb71ddefd85d862410256c3e2b027de3970"; \
    open("/app/snatch.py", "wb").write(data)'

COPY run_snatch.py /app/run_snatch.py
RUN chmod +x /app/run_snatch.py

RUN printf '%s\n' \
  '#!/bin/sh' \
  'set -eu' \
  'mkdir -p /root/.oci /root/.ssh' \
  'chmod 700 /root/.oci /root/.ssh' \
  'printf "%s" "$OCI_KEY_B64" | base64 -d > /root/.oci/oci_api_key.pem' \
  'chmod 600 /root/.oci/oci_api_key.pem' \
  'printf "%s" "$OCI_CONFIG_B64" | base64 -d > /root/.oci/config' \
  'chmod 600 /root/.oci/config' \
  'printf "%s\n" "$SSH_PUBLIC_KEY" > /root/.ssh/id_ed25519.pub' \
  'export OCI_CONFIG_FILE=/root/.oci/config' \
  'export SSH_PUBLIC_KEY_FILE=/root/.ssh/id_ed25519.pub' \
  'exec python3 -u /app/run_snatch.py' \
  > /app/entrypoint.sh && chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]
