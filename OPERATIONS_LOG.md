# OPERATIONS_LOG

Date: 2026-03-22 (UTC)
Project root: `/root/call_for_vllm`

## 1. 初始下载与存储排障

1. 检查磁盘与工具可用性：确认有 `huggingface-cli`。
2. 首次尝试下载 `WilliamCHN/LawLLM-7B-AWQ` 到 `/autodl-pub/data/LawLLM-7B-AWQ`。
3. 失败：`Read-only file system`。
4. 继续排查挂载与权限：确认 `/autodl-pub/data` 不可写，`/root/autodl-tmp` 可写。
5. 改为下载到 `/root/autodl-tmp/LawLLM-7B-AWQ`。
6. 再次受阻：到 `huggingface.co:443` 连接超时。
7. 网络诊断：`huggingface.co` 超时，`hf-mirror.com` 可达。
8. 切换到镜像下载：
   - `HF_ENDPOINT=https://hf-mirror.com huggingface-cli download ...`
9. 持续监控下载进度，完成 13 文件拉取。
10. 下载后校验：目录约 `5.3G`，关键权重分片齐全。

## 2. vLLM 后端脚本初版搭建

1. 检查工作目录结构，确认 `scripts` 还不存在。
2. 检查环境：`Python 3.10.8`、`vllm` 可导入、GPU 为 `RTX 2080 Ti 22528 MiB`。
3. 新建脚本与目录：
   - `/root/call_for_vllm/scripts/start_vllm.sh`
   - `/root/call_for_vllm/scripts/stop_vllm.sh`
   - `/root/call_for_vllm/scripts/ask_once.py`
   - `/root/call_for_vllm/scripts/smoke_test.sh`
   - `/root/call_for_vllm/logs`
   - `/root/call_for_vllm/run`
4. 初版默认模型：`/root/autodl-tmp/LawLLM-7B-AWQ`，含 `--quantization awq`。
5. 冒烟测试流程可通，但输出出现大量异常字符/`!`。

## 3. AWQ 异常定位

1. 调整采样参数（温度、top_p、repetition_penalty）后问题仍在。
2. 分别测试 `/v1/chat/completions` 与 `/v1/completions`，仍异常。
3. 测试 `--enforce-eager` 和 `--generation-config vllm`，仍异常。
4. 用 `transformers + awq` 直推同一模型，输出正常。
5. 结论：模型文件本身可用，问题集中在当前 vLLM 路径/环境组合。

## 4. 按用户要求切到“非 AWQ + vLLM”路线

1. 检索同系列非 AWQ 仓库，确认 `ShengbinYue/LawLLM-7B` 可用。
2. 下载到 `/root/autodl-tmp/LawLLM-7B`（约 `15G`，四分片）。
3. 修改脚本默认配置：
   - `MODEL_PATH` 改为 `/root/autodl-tmp/LawLLM-7B`
   - `MODEL_NAME` 改为 `lawllm-7b`
   - 移除强制 `--quantization awq`，改为可选 `QUANTIZATION`
4. 同步修改：
   - `ask_once.py` 默认模型为 `lawllm-7b`
   - `smoke_test.sh` 默认模型为 `lawllm-7b`

## 5. vLLM 安装路径排障与升级

1. 发现当时 vLLM 为 editable 形式（导入路径来自 `/root/vllm`）。
2. 升级为官方 wheel：`vllm==0.8.5.post1`。
3. 确认导入路径恢复到 `site-packages`，非 editable。
4. 重新冒烟测试，输出恢复正常中文。

## 6. 启动稳定性优化

1. 复现“刚启动就请求 -> Connection refused”。
2. 修改 `start_vllm.sh`：
   - 默认 `WAIT_FOR_READY=1`
   - 启动后轮询 `/v1/models` 并校验 `MODEL_NAME`
   - 就绪后才返回，避免抢跑请求
3. 复测：`start_vllm.sh && ask_once.py` 串行调用可稳定成功。

## 7. 显存监控与容量结论（2080Ti）

1. 进行“启动阶段 + 推理阶段”显存采样。
2. 结果：
   - 启动峰值约 `18819 MiB`
   - 推理峰值约 `18885 MiB`
3. vLLM日志拆分：
   - 预算约 `19.34 GiB`（按 `gpu_memory_utilization=0.90`）
   - 权重约 `14.25 GiB`
   - 激活约 `1.40 GiB`
   - KV Cache 约 `3.63 GiB`
4. 结论：当前配置下 7B 可在 `RTX 2080 Ti` 稳定运行。

## 8. 前端实现（仅单轮）

1. 在 `/root/call_for_vllm/front_end` 创建并实现：
   - `index.html`
   - `style.css`
   - `app.js`
   - `start_frontend.sh`
   - `README.md`
2. 功能：
   - 单轮调用 `POST /v1/chat/completions`
   - 健康检查 `GET /v1/models`
   - 错误提示（连接失败/超时/HTTP错误）
   - 高级参数（base_url/model/max_tokens/temperature）
3. 后续按反馈补充：
   - 页面可见可改的 `system prompt` 输入框
   - 请求结构明确为 `system + user`
   - 前端脚本版本参数防缓存

## 9. 提示词结构统一为 system + user

1. 修改后端单次脚本 `ask_once.py`：
   - 默认系统提示词：
     - `你是LawLLM，一个由复旦大学DISC实验室创造的法律助手。`
   - 请求消息结构改为：
     - `system + user`
   - 增加 `--system` 可覆盖参数
2. 修改前端 `app.js`：
   - 请求消息结构改为 `system + user`
   - 默认系统提示词可在界面编辑并持久化

## 10. 本地代码 API 客户端（SSH隧道模式）

1. 在 `/root/call_for_vllm/api` 实现：
   - `client.py`
   - `cli.py`
   - `example_local_call.py`
   - `README.md`
   - `__init__.py`
2. 默认约定：
   - `base_url = http://127.0.0.1:18000`
   - 只走 SSH 隧道模式（本地 18000 -> 服务器 8000）
3. 功能：
   - `health_check()`
   - `ask_once()`（system + user）
   - 统一错误类型（连接/HTTP/响应结构）
4. 测试：
   - 临时搭建本地转发模拟隧道，验证 `--health` 与问答成功
   - 关闭转发后验证正确报错（连接拒绝）
   - 清理临时转发进程，释放 18000 端口

## 11. Windows 本地使用指导（已交付）

1. 服务器启动 vLLM：
   - `bash /root/call_for_vllm/scripts/start_vllm.sh`
2. Windows 建隧道：
   - `ssh -N -p 10288 -L 18000:127.0.0.1:8000 root@connect.cqa1.seetacloud.com`
3. 本地代码调用：
   - `python cli.py --health`
   - `python cli.py "..."`
   - 或通过 `LawLLMClient().ask_once(...)`

## 12. 当前关键文件（最终态）

### scripts
- `/root/call_for_vllm/scripts/start_vllm.sh`
- `/root/call_for_vllm/scripts/stop_vllm.sh`
- `/root/call_for_vllm/scripts/ask_once.py`
- `/root/call_for_vllm/scripts/smoke_test.sh`

### front_end
- `/root/call_for_vllm/front_end/index.html`
- `/root/call_for_vllm/front_end/style.css`
- `/root/call_for_vllm/front_end/app.js`
- `/root/call_for_vllm/front_end/start_frontend.sh`
- `/root/call_for_vllm/front_end/README.md`

### api
- `/root/call_for_vllm/api/client.py`
- `/root/call_for_vllm/api/cli.py`
- `/root/call_for_vllm/api/example_local_call.py`
- `/root/call_for_vllm/api/README.md`
- `/root/call_for_vllm/api/__init__.py`

## 13. 关键决策摘要

1. 存储：`/autodl-pub/data` 只读，统一改用 `/root/autodl-tmp`。
2. 下载：`huggingface.co` 不通，统一走 `hf-mirror.com`。
3. 推理：AWQ 在当前环境下输出异常，改为非 AWQ 权重 + vLLM。
4. 稳定性：将 vLLM 从 editable 切换到官方 wheel `0.8.5.post1`。
5. 交互：启动脚本默认等待服务就绪，避免连接拒绝。
6. 提示词：全链路统一 `system + user` 结构。
