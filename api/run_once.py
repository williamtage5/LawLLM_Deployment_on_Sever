from client import LawLLMClient

client = LawLLMClient()  # 默认 http://127.0.0.1:18000
res = client.ask_once("请简要列出民法典第1条")
print(res.answer)
