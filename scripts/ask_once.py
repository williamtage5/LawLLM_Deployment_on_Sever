#!/usr/bin/env python3
import argparse
import json
import sys
import urllib.error
import urllib.request


def main() -> int:
    parser = argparse.ArgumentParser(description="Single-turn QA via vLLM OpenAI-compatible API")
    parser.add_argument("question", nargs="?", default="请用一句话解释什么是合同中的要约。")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--model", default="lawllm-7b")
    parser.add_argument(
        "--system",
        default="你是LawLLM，一个由复旦大学DISC实验室创造的法律助手。",
        help="System prompt for role/persona control.",
    )
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--temperature", type=float, default=0.2)
    args = parser.parse_args()

    payload = {
        "model": args.model,
        "messages": [
            {"role": "system", "content": args.system},
            {"role": "user", "content": args.question},
        ],
        "temperature": args.temperature,
        "max_tokens": args.max_tokens,
    }

    req = urllib.request.Request(
        url=f"{args.base_url}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer dummy",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"HTTPError: {e.code} {e.reason}", file=sys.stderr)
        try:
            print(e.read().decode("utf-8"), file=sys.stderr)
        except Exception:
            pass
        return 1
    except Exception as e:
        print(f"Request failed: {e}", file=sys.stderr)
        return 1

    try:
        answer = body["choices"][0]["message"]["content"].strip()
    except Exception:
        print("Unexpected response:")
        print(json.dumps(body, ensure_ascii=False, indent=2))
        return 1

    print(answer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
