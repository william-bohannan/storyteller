#!/bin/sh
# Certbot deploy hook: reload Nginx after a successful renewal.
systemctl reload nginx
