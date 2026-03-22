# LawLLM Frontend (Single Turn)

## 1. 启动后端 vLLM

```bash
bash /root/call_for_vllm/scripts/start_vllm.sh
```

## 2. 启动前端静态服务

```bash
bash /root/call_for_vllm/front_end/start_frontend.sh
```

默认地址：

- `http://127.0.0.1:3000`

## 3. 使用方式

- 在输入框输入问题，点击“发送单轮请求”。
- 页面只发送当前问题，不带历史消息。
- 可在“高级配置”里修改 API Base URL、模型名、max_tokens、temperature。

## 4. 常见问题

- 如果提示离线或请求失败，请先确认：

```bash
curl http://127.0.0.1:8000/v1/models
```

- 若返回 JSON，则后端在线。
- 若连接失败，请先重新启动 vLLM。
