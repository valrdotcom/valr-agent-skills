#!/usr/bin/env python3
"""Open a bounded VALR WebSocket session and print one JSON message per line."""

import argparse
import json
import sys
import time

from valr_request import DEFAULT_BASE_URL, get_credentials, sign_request


def json_message(value):
    try:
        message = json.loads(value)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a JSON object") from None
    if not isinstance(message, dict) or not isinstance(message.get("type"), str):
        raise argparse.ArgumentTypeError("expected a JSON object with a string type")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("channel", choices=("trade", "account"))
    parser.add_argument("--message", action="append", type=json_message, default=[],
                        help="JSON message to send after connecting; may be repeated")
    parser.add_argument("--seconds", type=int, default=10, help="Listen time (default: 10 seconds)")
    parser.add_argument("--public", action="store_true", help="Connect to trade without credentials")
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("--seconds must be positive")
    if args.public and args.channel != "trade":
        parser.error("--public is only supported on the trade channel")

    api_key, api_secret = get_credentials() if not args.public else ("", "")
    if bool(api_key) != bool(api_secret) or (args.channel == "account" and not api_key):
        parser.error("both VALR API credentials are required for an authenticated connection")

    try:
        import websocket
    except ImportError:
        parser.error("install the optional websocket-client package to use this script")

    path = f"/ws/{args.channel}"
    url = DEFAULT_BASE_URL.replace("https://", "wss://", 1) + path
    headers = {}
    if api_key:
        timestamp = int(time.time() * 1000)
        headers = {
            "X-VALR-API-KEY": api_key,
            "X-VALR-TIMESTAMP": str(timestamp),
            "X-VALR-SIGNATURE": sign_request(api_secret, timestamp, "GET", path),
        }

    try:
        connection = websocket.create_connection(url, header=headers, timeout=10, redirect_limit=0)
        if connection.getstatus() != 101:
            connection.shutdown()
            print("VALR did not upgrade the WebSocket connection.", file=sys.stderr)
            return 1
        try:
            for message in args.message:
                connection.send(message)

            deadline = time.monotonic() + args.seconds
            next_ping = time.monotonic() + 30
            while (now := time.monotonic()) < deadline:
                if now >= next_ping:
                    connection.send('{"type":"PING"}')
                    next_ping = now + 30
                connection.settimeout(min(deadline, next_ping) - now)
                try:
                    message = connection.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                if not message:
                    print("VALR closed the WebSocket before the listen time elapsed.", file=sys.stderr)
                    return 1
                if isinstance(message, bytes):
                    message = message.decode("utf-8")
                json.loads(message)
                print(message.replace("\r", " ").replace("\n", " "), flush=True)
        finally:
            connection.close(timeout=1)
    except (OSError, ValueError, websocket.WebSocketException) as error:
        print(f"VALR WebSocket session failed ({type(error).__name__}).", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130

    return 0


if __name__ == "__main__":
    sys.exit(main())
