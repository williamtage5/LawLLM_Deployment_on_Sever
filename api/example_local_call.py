#!/usr/bin/env python3
from client import LawLLMClient


if __name__ == "__main__":
    client = LawLLMClient()
    result = client.ask_once("请简要列出民法典第1条")
    print(result.answer)
