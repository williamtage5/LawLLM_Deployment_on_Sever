# Local API Client (SSH Tunnel Mode Only)

这个目录用于“本地代码调用服务器模型”的单轮问答客户端。

## 约定模式

只支持 SSH 隧道模式：

- 本地调用地址：`http://127.0.0.1:18000`
- 对应服务器 vLLM：`127.0.0.1:8000`

## 1) 服务器端

先在服务器启动 vLLM：

```bash
bash /root/call_for_vllm/scripts/start_vllm.sh
```

## 2) Windows 本地建立隧道

```powershell
ssh -N -p 10288 -L 18000:127.0.0.1:8000 root@connect.cqa1.seetacloud.com
```

## 3) 本地代码调用

### 方式A：CLI

```bash
python /root/call_for_vllm/api/cli.py --health
python /root/call_for_vllm/api/cli.py "请简要列出民法典第1条"
```

### 方式B：Python代码

```python
from client import LawLLMClient

client = LawLLMClient()  # 默认连 http://127.0.0.1:18000
result = client.ask_once("请简要列出民法典第1条")
print(result.answer)
```

## 可选环境变量

- `LAWLLM_BASE_URL`（默认 `http://127.0.0.1:18000`）
- `LAWLLM_MODEL`（默认 `lawllm-7b`）
- `LAWLLM_TIMEOUT`（默认 `120` 秒）
- `LAWLLM_API_KEY`（默认 `dummy`）
