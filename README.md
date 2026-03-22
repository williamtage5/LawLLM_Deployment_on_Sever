# LawLLM on AutoDL (vLLM)

## 中文部分

### 1. 项目简介
本项目在 AutoDL 服务器上部署 LawLLM，并提供两种单轮问答访问方式：
1. 浏览器前端页面调用（`front_end/`）
2. 本地代码调用（`api/`，通过 SSH 隧道）

---

### 2. 运行环境

#### 2.1 AutoDL 实例配置（按你实际选区）
- 镜像：`vllm-project/vllm/VLLM_simple:v0.8.3`
- GPU 规格：`RTX 2080 Ti x2 (22GB)` 机型
- CPU：`12 vCPU Intel Xeon Platinum 8336C @ 2.30GHz`
- 内存：`45GB`
- 磁盘：系统盘 `30GB`，数据盘 `50GB SSD`

#### 2.2 兼容性说明
虽然机型是 `RTX 2080 Ti x2`，但某些运行场景中容器里可见 GPU 可能是单卡（例如 `nvidia-smi` 只显示一张 2080Ti）。本仓库流程已按“单卡可见”完成验证。

---

### 3. 模型选择、AWQ 问题与解决方案

#### 3.1 最初尝试
最初使用：`WilliamCHN/LawLLM-7B-AWQ`。

#### 3.2 为什么最终没有使用 AWQ
在当前环境（Turing 架构 2080Ti + vLLM 路径）下，AWQ 模型通过 vLLM 推理出现异常输出（乱码、重复符号）。
对照测试中，同一 AWQ 权重在 `transformers + awq` 可正常输出，说明权重文件本身并非损坏，问题在该环境下的 vLLM 兼容路径。

#### 3.3 最终方案
切换为非 AWQ 权重：`ShengbinYue/LawLLM-7B`，并使用官方 wheel 版 vLLM（`0.8.5.post1`）后稳定。

---

### 4. 什么是 vLLM
vLLM 是一个面向大语言模型推理的高性能服务引擎，核心目标是更高吞吐、更好显存利用和标准化 API 服务。

关键点：
- 提供 OpenAI 兼容接口（如 `/v1/chat/completions`）
- 支持模型服务化部署，便于被前端、脚本、后端统一调用
- 对推理过程做显存与调度优化，适合在线推理场景

---

### 5. 仓库结构

```text
/root/call_for_vllm
├─ scripts/
│  ├─ start_vllm.sh
│  ├─ stop_vllm.sh
│  ├─ ask_once.py
│  └─ smoke_test.sh
├─ front_end/
│  ├─ index.html
│  ├─ style.css
│  ├─ app.js
│  ├─ start_frontend.sh
│  └─ README.md
├─ api/
│  ├─ client.py
│  ├─ cli.py
│  ├─ example_local_call.py
│  └─ README.md
├─ logs/
├─ run/
└─ README.md
```

---

### 6. 服务器侧启动

#### 6.1 启动 vLLM
```bash
bash /root/call_for_vllm/scripts/start_vllm.sh
```

#### 6.2 服务检查
```bash
curl http://127.0.0.1:8000/v1/models
```

#### 6.3 停止 vLLM
```bash
bash /root/call_for_vllm/scripts/stop_vllm.sh
```

---

### 7. 本地调用方式 A：网页前端

#### 7.1 服务器侧启动
```bash
bash /root/call_for_vllm/scripts/start_vllm.sh
bash /root/call_for_vllm/front_end/start_frontend.sh
```

#### 7.2 Windows 本地 SSH 隧道
优先使用：
```powershell
ssh -N -p 10288 -L 3000:127.0.0.1:3000 -L 8000:127.0.0.1:8000 root@connect.cqa1.seetacloud.com
```

如果 Windows 本地端口绑定失败，请改用备用本地端口：
```powershell
ssh -N -p 10288 -L 13000:127.0.0.1:3000 -L 18000:127.0.0.1:8000 root@connect.cqa1.seetacloud.com
```

#### 7.3 浏览器访问
- 默认映射：`http://127.0.0.1:3000`
- 备用映射：`http://127.0.0.1:13000`

前端高级设置里：
- API Base URL 默认：`http://127.0.0.1:8000`
- 如果走备用端口：`http://127.0.0.1:18000`

---

### 8. 本地调用方式 B：本地代码客户端
该方式使用 `api/client.py` 和 `api/cli.py`。

#### 8.1 先建立 SSH 隧道（必须）
```powershell
ssh -N -p 10288 -L 18000:127.0.0.1:8000 root@connect.cqa1.seetacloud.com
```

#### 8.2 CLI 调用
```bash
python cli.py --health
python cli.py "请简要列出民法典第1条"
```

#### 8.3 Python 代码调用
```python
from client import LawLLMClient

client = LawLLMClient()  # 默认 http://127.0.0.1:18000
res = client.ask_once("请简要列出民法典第1条")
print(res.answer)
print(res.latency_ms)
```

---

### 9. 提示词结构
项目统一使用 `system + user` 结构，不手写 chat template。
默认 system 提示词：
`你是LawLLM，一个由复旦大学DISC实验室创造的法律助手。`

---

### 10. 显存占用观测
在 `RTX 2080 Ti (22.5GB)`、`max_model_len=2048`、`gpu_memory_utilization=0.90` 下，`ShengbinYue/LawLLM-7B` 可稳定运行。
历史实测峰值约 18.8GB（启动/推理）。

---

### 11. 常见问题（FAQ）

#### Q1. 调用时报 `Connection refused`
可能原因：
- 服务未启动或尚未 ready
- SSH 隧道未建立或端口映射错误

快速检查：
```bash
curl http://127.0.0.1:8000/v1/models
python cli.py --health
```

#### Q2. Windows 报 `bind ... Permission denied`
请改用备用本地端口（如 `13000` 和 `18000`）。

#### Q3. 前端改动没生效
浏览器强制刷新缓存（`Ctrl+F5`）。

---

### 12. 安全说明
推荐使用 SSH 隧道模式访问，不直接暴露 vLLM 端口到公网。


## English Section

### 1. Overview
This project deploys LawLLM on an AutoDL server and provides two single-turn QA access modes:
1. Browser frontend (`front_end/`)
2. Local code client (`api/`, via SSH tunnel)

---

### 2. Runtime Environment

#### 2.1 AutoDL Instance Spec (your selected profile)
- Image: `vllm-project/vllm/VLLM_simple:v0.8.3`
- GPU SKU: `RTX 2080 Ti x2 (22GB)`
- CPU: `12 vCPU Intel Xeon Platinum 8336C @ 2.30GHz`
- Memory: `45GB`
- Disk: `30GB` system disk + `50GB SSD` data disk

#### 2.2 Compatibility Note
Although the instance SKU is `RTX 2080 Ti x2`, some runtime sessions may expose only one GPU inside the container (for example, `nvidia-smi` shows one 2080Ti). This repository was validated in a single-visible-GPU runtime.

---

### 3. Model Choice, AWQ Issue, and Fix

#### 3.1 First attempt
Initial model: `WilliamCHN/LawLLM-7B-AWQ`.

#### 3.2 Why AWQ was not used in the final route
In this environment (Turing 2080Ti + current vLLM path), the AWQ model produced abnormal outputs via vLLM (garbled/repeated symbols).
A/B checks showed the same AWQ weights worked under `transformers + awq`, meaning the weights were fine and the issue was in this vLLM compatibility path.

#### 3.3 Final solution
Switched to non-AWQ weights: `ShengbinYue/LawLLM-7B`, and used official wheel-based vLLM (`0.8.5.post1`) for stable behavior.

---

### 4. What is vLLM
vLLM is a high-performance inference and serving engine for LLMs, designed for higher throughput, better VRAM utilization, and standardized API serving.

Key points:
- OpenAI-compatible APIs (for example, `/v1/chat/completions`)
- Service-style deployment for unified frontend/script/backend access
- Runtime memory and scheduling optimizations for online inference workloads

---

### 5. Repository Structure

```text
/root/call_for_vllm
├─ scripts/
│  ├─ start_vllm.sh
│  ├─ stop_vllm.sh
│  ├─ ask_once.py
│  └─ smoke_test.sh
├─ front_end/
│  ├─ index.html
│  ├─ style.css
│  ├─ app.js
│  ├─ start_frontend.sh
│  └─ README.md
├─ api/
│  ├─ client.py
│  ├─ cli.py
│  ├─ example_local_call.py
│  └─ README.md
├─ logs/
├─ run/
└─ README.md
```

---

### 6. Server-side Start

#### 6.1 Start vLLM
```bash
bash /root/call_for_vllm/scripts/start_vllm.sh
```

#### 6.2 Health check
```bash
curl http://127.0.0.1:8000/v1/models
```

#### 6.3 Stop vLLM
```bash
bash /root/call_for_vllm/scripts/stop_vllm.sh
```

---

### 7. Local Method A: Frontend Page

#### 7.1 Start on server
```bash
bash /root/call_for_vllm/scripts/start_vllm.sh
bash /root/call_for_vllm/front_end/start_frontend.sh
```

#### 7.2 Windows local SSH tunnel
Preferred:
```powershell
ssh -N -p 10288 -L 3000:127.0.0.1:3000 -L 8000:127.0.0.1:8000 root@connect.cqa1.seetacloud.com
```

If local port binding fails on Windows, use alternate local ports:
```powershell
ssh -N -p 10288 -L 13000:127.0.0.1:3000 -L 18000:127.0.0.1:8000 root@connect.cqa1.seetacloud.com
```

#### 7.3 Open in browser
- Default mapping: `http://127.0.0.1:3000`
- Alternate mapping: `http://127.0.0.1:13000`

In frontend advanced settings:
- API Base URL default: `http://127.0.0.1:8000`
- If using alternate mapping: `http://127.0.0.1:18000`

---

### 8. Local Method B: Local Code Client
This method uses `api/client.py` and `api/cli.py`.

#### 8.1 Build SSH tunnel first (required)
```powershell
ssh -N -p 10288 -L 18000:127.0.0.1:8000 root@connect.cqa1.seetacloud.com
```

#### 8.2 CLI usage
```bash
python cli.py --health
python cli.py "Please briefly list Article 1 of the Civil Code"
```

#### 8.3 Python usage
```python
from client import LawLLMClient

client = LawLLMClient()  # default: http://127.0.0.1:18000
res = client.ask_once("Please briefly list Article 1 of the Civil Code")
print(res.answer)
print(res.latency_ms)
```

---

### 9. Prompt Structure
This project uses a unified `system + user` message structure and does not manually render chat templates in client code.
Default system prompt:
`你是LawLLM，一个由复旦大学DISC实验室创造的法律助手。`

---

### 10. Observed VRAM Footprint
Under `RTX 2080 Ti (22.5GB)`, `max_model_len=2048`, and `gpu_memory_utilization=0.90`, `ShengbinYue/LawLLM-7B` runs stably.
Observed startup/inference peaks were around ~18.8GB VRAM.

---

### 11. FAQ

#### Q1. `Connection refused` when calling API
Possible causes:
- Service not started or not ready yet
- SSH tunnel not established or port mapping is wrong

Quick checks:
```bash
curl http://127.0.0.1:8000/v1/models
python cli.py --health
```

#### Q2. Windows reports `bind ... Permission denied`
Use alternate local ports (for example, `13000` and `18000`).

#### Q3. Frontend changes are not visible
Hard-refresh browser cache (`Ctrl+F5`).

---

### 12. Security Note
Prefer SSH tunneling for local access. Do not expose vLLM directly to the public internet.
