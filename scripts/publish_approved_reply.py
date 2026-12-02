#!/usr/bin/env python3
"""Publish one Notion-approved reply to its original Facebook comment.

Sensitive content and credentials are deliberately never printed.
"""
from __future__ import annotations
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

NOTION_API = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"

class SafeFailure(Exception):
    pass

def request_json(url: str, *, method: str = "GET", headers: dict[str, str] | None = None,
                 body: dict | None = None, form: dict[str, str] | None = None) -> dict:
    data = None
    request_headers = dict(headers or {})
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode("utf-8")
        request_headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, headers=request_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as exc:
        raise SafeFailure(f"Provider request failed (HTTP {exc.code}).") from None
    except (urllib.error.URLError, TimeoutError):
        raise SafeFailure("Provider request failed or timed out; verify provider status before retrying.") from None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise SafeFailure("Provider returned an unreadable response.") from None

def rich_text_value(prop: dict) -> str:
    return "".join(part.get("plain_text", "") for part in prop.get("rich_text", []))

def main() -> int:
    page_id = os.environ.get("NOTION_PAGE_ID", "").strip()
    notion_token = os.environ.get("NOTION_TOKEN", "").strip()
    meta_token = os.environ.get("META_PAGE_ACCESS_TOKEN", "").strip()
    graph_version = os.environ.get("META_GRAPH_API_VERSION", "").strip()
    if not page_id or not notion_token or not meta_token or not graph_version:
        raise SafeFailure("Required workflow configuration is missing.")

    notion_headers = {"Authorization": f"Bearer {notion_token}", "Notion-Version": NOTION_VERSION}
    page = request_json(f"{NOTION_API}/pages/{urllib.parse.quote(page_id)}", headers=notion_headers)
    props = page.get("properties", {})
    status = props.get("Status", {}).get("select", {}).get("name")
    if status != "Approved":
        print("Skipped: Notion status is not Approved.")
        return 0

    comment_id = rich_text_value(props.get("Comment ID", {})).strip()
    reply = rich_text_value(props.get("Suggested Reply", {})).strip()
    if not comment_id or not reply:
        raise SafeFailure("Approved Notion item is missing its comment ID or reply.")
    if len(reply) > 8000:
        raise SafeFailure("Approved reply exceeds the supported safety limit.")

    graph_url = f"https://graph.facebook.com/{graph_version}/{urllib.parse.quote(comment_id, safe='')}/comments"
    result = request_json(graph_url, method="POST", form={"message": reply, "access_token": meta_token})
    if not result.get("id"):
        raise SafeFailure("Meta did not confirm creation of the reply.")

    request_json(f"{NOTION_API}/pages/{urllib.parse.quote(page_id)}", method="PATCH",
                 headers=notion_headers,
                 body={"properties": {"Status": {"select": {"name": "Published"}}}})
    print("Success: Meta confirmed the reply and Notion status is Published.")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except SafeFailure as exc:
        print(f"Stopped safely: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception:
        print("Stopped safely due to an unexpected error. No sensitive data was logged.", file=sys.stderr)
        sys.exit(1)
