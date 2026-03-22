#!/usr/bin/env python3
import argparse
import json
import sys

from client import DEFAULT_SYSTEM_PROMPT, LawLLMClient, LawLLMError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="LawLLM single-turn local client over SSH tunnel")
    parser.add_argument("prompt", nargs="?", help="User prompt for single-turn QA")
    parser.add_argument("--base-url", default=None, help="Default http://127.0.0.1:18000")
    parser.add_argument("--model", default=None, help="Default lawllm-7b")
    parser.add_argument("--system", default=DEFAULT_SYSTEM_PROMPT)
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--health", action="store_true", help="Check tunnel + model availability")
    parser.add_argument("--json", action="store_true", help="Print full JSON result")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    client = LawLLMClient(base_url=args.base_url, model=args.model)

    try:
        if args.health:
            result = client.health_check()
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result.get("ok") else 2

        if not args.prompt:
            print("prompt is required unless --health is used", file=sys.stderr)
            return 2

        result = client.ask_once(
            prompt=args.prompt,
            system_prompt=args.system,
            max_tokens=args.max_tokens,
            temperature=args.temperature,
        )

        if args.json:
            print(
                json.dumps(
                    {
                        "answer": result.answer,
                        "model": result.model,
                        "latency_ms": result.latency_ms,
                        "raw_response": result.raw_response,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            print(result.answer)
        return 0

    except LawLLMError as e:
        print(f"LawLLMError: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
