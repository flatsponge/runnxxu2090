#!/usr/bin/env python3
import json
import os
import sys
import urllib.error
import urllib.request

import snatch


def _read_region(oci_config_file: str, profile: str) -> str:
    try:
        import oci
        return oci.config.from_file(oci_config_file, profile).get("region", "")
    except Exception:
        return ""


def notify_resend(api_key: str, from_addr: str, to_raw: str, subject: str, text: str) -> bool:
    if not (api_key and from_addr and to_raw):
        return False
    recipients = [a.strip() for a in to_raw.split(",") if a.strip()]
    if not recipients:
        return False
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps({
            "from": from_addr,
            "to": recipients,
            "subject": subject,
            "text": text,
        }).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "oracle-snatch/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            snatch.log(f"Resend email sent (HTTP {resp.status}): {resp.read().decode('utf-8', 'replace')[:200]}")
            return True
    except urllib.error.HTTPError as exc:
        snatch.log(f"Resend email failed (HTTP {exc.code}): {exc.read().decode('utf-8', 'replace')[:300]}")
    except Exception as exc:
        snatch.log(f"Resend email failed: {exc}")
    return False


_orig_notify = snatch.notify


def _patched_notify(cfg, text):
    _orig_notify(cfg, text)
    api_key = (os.environ.get("RESEND_API_KEY") or "").strip()
    from_addr = (os.environ.get("RESEND_FROM") or "oracle-snatch@send.dived.io").strip()
    to_raw = (os.environ.get("RESEND_TO") or "").strip()
    if api_key and to_raw:
        region = _read_region(cfg.get("oci_config_file", "~/.oci/config"), cfg.get("oci_profile", "DEFAULT"))
        label = (os.environ.get("SNATCH_LABEL") or region or cfg.get("display_name") or "oracle").strip()
        name = cfg.get("display_name", "arm-vm")
        body = (
            f"{text}\n\n"
            f"Region: {label}\n"
            f"Instance: {name}\n"
            f"Shape: {snatch.SHAPE} ({cfg.get('ocpus'):g} OCPU / {cfg.get('memory_gb'):g} GB RAM / {cfg.get('boot_volume_gb')} GB boot)\n"
        )
        notify_resend(api_key, from_addr, to_raw, f"Oracle ARM VM Snatched! [{label}] — {name}", body)


snatch.notify = _patched_notify

if __name__ == "__main__":
    sys.exit(snatch.main())
