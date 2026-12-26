FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04
ARG KEYCLOAK=26.8.4
# OpenLDAP est installé mais ne démarre pas seul : `make demarrer` le lance avec les données de l'atelier.
RUN printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d && chmod +x /usr/sbin/policy-rc.d \
 && apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      slapd ldap-utils make openjdk-21-jre-headless \
      python3 python3-ldap3 python3-yaml python3-flask python3-requests python3-jwt python3-cryptography \
 && rm -rf /var/lib/apt/lists/*
# Keycloak, depuis la page officielle des versions du projet
RUN mkdir -p /opt/keycloak \
 && curl -fsSL "https://github.com/keycloak/keycloak/releases/download/${KEYCLOAK}/keycloak-${KEYCLOAK}.tar.gz" \
    | tar xz -C /opt/keycloak --strip-components=1 \
 && chown -R vscode:vscode /opt/keycloak
ENV KC_HOME=/opt/keycloak
