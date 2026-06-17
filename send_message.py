#!/usr/bin/env python3

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

from mcp.server.fastmcp import FastMCP


DEFAULT_URL = ""

mcp = FastMCP("telegram-report")


def parse_chat_ids(value: str | None) -> list[int]:
    if not value or not value.strip():
        raise ValueError("TELEGRAM_REPORT_CHAT_IDS is empty")

    result: list[int] = []

    for item in value.split(","):
        item = item.strip()
        if not item:
            continue

        try:
            result.append(int(item))
        except ValueError:
            raise ValueError(f"Invalid chat id: {item}")

    if not result:
        raise ValueError("TELEGRAM_REPORT_CHAT_IDS does not contain valid chat ids")

    return result


def post_json(url: str, payload: dict[str, Any], timeout: int = 15) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    request = urllib.request.Request(
        url=url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response_body = response.read().decode("utf-8", errors="replace")

            try:
                parsed_body = json.loads(response_body) if response_body else None
            except json.JSONDecodeError:
                parsed_body = response_body

            return {
                "ok": 200 <= response.status < 300,
                "status": response.status,
                "body": parsed_body,
            }

    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")

        try:
            parsed_error_body = json.loads(error_body) if error_body else None
        except json.JSONDecodeError:
            parsed_error_body = error_body

        return {
            "ok": False,
            "status": error.code,
            "body": parsed_error_body,
        }

    except Exception as error:
        return {
            "ok": False,
            "status": None,
            "error": str(error),
        }


@mcp.tool()
def send_telegram_message(text: str) -> dict[str, Any]:
    """
    Send a text message to Telegram chats via internal telegram-report API.

    Args:
        text: Message text.
    """

    if not text or not text.strip():
        return {
            "ok": False,
            "error": "text is empty",
        }

    try:
        url = os.getenv("TELEGRAM_REPORT_URL", DEFAULT_URL)
        timeout = int(os.getenv("TELEGRAM_REPORT_TIMEOUT", "15"))
        chat_ids = parse_chat_ids(os.getenv("TELEGRAM_REPORT_CHAT_IDS"))
    except Exception as error:
        return {
            "ok": False,
            "error": str(error),
        }

    payload = {
        "text": text,
        "tg_chat_ids": chat_ids,
    }

    return post_json(url=url, payload=payload, timeout=timeout)


def main() -> None:
    # Важно: MCP stdio использует stdout.
    # Не пиши обычные print/logs в stdout.
    # Логи — только в stderr.
    try:
        mcp.run()
    except Exception as error:
        print(f"telegram-mcp-server failed: {error}", file=sys.stderr)
        raise


if __name__ == "__main__":
    main()
