const statusBadge = document.getElementById("statusBadge");
const modelName = document.getElementById("modelName");
const questionInput = document.getElementById("questionInput");
const sendBtn = document.getElementById("sendBtn");
const clearBtn = document.getElementById("clearBtn");
const answerBox = document.getElementById("answerBox");
const errorBox = document.getElementById("errorBox");
const latencyText = document.getElementById("latencyText");

const baseUrlInput = document.getElementById("baseUrlInput");
const modelInput = document.getElementById("modelInput");
const systemInput = document.getElementById("systemInput");
const maxTokensInput = document.getElementById("maxTokensInput");
const temperatureInput = document.getElementById("temperatureInput");
const DEFAULT_SYSTEM_PROMPT =
  "你是LawLLM，一个由复旦大学DISC实验室创造的法律助手。";

function defaultBaseUrl() {
  const host = window.location.hostname || "127.0.0.1";
  return `http://${host}:8000`;
}

function setStatus(text, kind = "pending") {
  statusBadge.textContent = text;
  statusBadge.className = `badge badge-${kind}`;
}

function setError(text) {
  if (!text) {
    errorBox.hidden = true;
    errorBox.textContent = "";
    return;
  }
  errorBox.hidden = false;
  errorBox.textContent = text;
}

async function fetchWithTimeout(url, options = {}, timeoutMs = 120000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const resp = await fetch(url, { ...options, signal: controller.signal });
    return resp;
  } finally {
    clearTimeout(timer);
  }
}

async function checkHealth() {
  const baseUrl = baseUrlInput.value.trim();
  const targetModel = modelInput.value.trim();
  try {
    const resp = await fetchWithTimeout(`${baseUrl}/v1/models`, {
      method: "GET"
    }, 8000);

    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }

    const data = await resp.json();
    const hit = (data.data || []).find((m) => m.id === targetModel);

    if (hit) {
      setStatus("在线", "ok");
      return true;
    }

    setStatus("在线(模型不匹配)", "pending");
    return false;
  } catch (_) {
    setStatus("离线", "bad");
    return false;
  }
}

async function askOnce() {
  const question = questionInput.value.trim();
  const baseUrl = baseUrlInput.value.trim();
  const model = modelInput.value.trim();
  const systemPrompt = (systemInput.value || "").trim() || DEFAULT_SYSTEM_PROMPT;
  const maxTokens = Number(maxTokensInput.value);
  const temperature = Number(temperatureInput.value);

  if (!question) {
    setError("请输入问题后再发送。");
    return;
  }

  setError("");
  latencyText.textContent = "";
  answerBox.textContent = "生成中...";
  sendBtn.disabled = true;

  const payload = {
    model,
    messages: [
      { role: "system", content: systemPrompt },
      { role: "user", content: question }
    ],
    max_tokens: Number.isFinite(maxTokens) ? maxTokens : 256,
    temperature: Number.isFinite(temperature) ? temperature : 0.2
  };

  const begin = performance.now();

  try {
    const resp = await fetchWithTimeout(
      `${baseUrl}/v1/chat/completions`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer dummy"
        },
        body: JSON.stringify(payload)
      },
      180000
    );

    const elapsed = Math.round(performance.now() - begin);
    latencyText.textContent = `耗时 ${elapsed}ms`;

    if (!resp.ok) {
      const text = await resp.text();
      throw new Error(`HTTP ${resp.status}: ${text}`);
    }

    const data = await resp.json();
    const content = data?.choices?.[0]?.message?.content?.trim();

    if (!content) {
      throw new Error("返回结构异常：未拿到回答内容");
    }

    answerBox.textContent = content;
    setError("");
    await checkHealth();
  } catch (err) {
    answerBox.textContent = "请求失败";

    if (err.name === "AbortError") {
      setError("请求超时：模型推理时间过长，请稍后重试。");
    } else if (String(err.message).includes("Failed to fetch")) {
      setError("无法连接到 vLLM 服务。请先执行 start_vllm.sh，并确认端口 8000 可访问。");
    } else {
      setError(`请求失败：${err.message}`);
    }

    setStatus("离线", "bad");
  } finally {
    sendBtn.disabled = false;
  }
}

function init() {
  const savedBase = localStorage.getItem("lawllm_base_url");
  const savedModel = localStorage.getItem("lawllm_model_name");
  const savedSystemPrompt = localStorage.getItem("lawllm_system_prompt");

  baseUrlInput.value = savedBase || defaultBaseUrl();
  modelInput.value = savedModel || "lawllm-7b";
  systemInput.value = savedSystemPrompt || DEFAULT_SYSTEM_PROMPT;
  modelName.textContent = modelInput.value.trim();

  baseUrlInput.addEventListener("change", () => {
    localStorage.setItem("lawllm_base_url", baseUrlInput.value.trim());
    checkHealth();
  });

  modelInput.addEventListener("change", () => {
    const val = modelInput.value.trim();
    modelName.textContent = val || "(未设置)";
    localStorage.setItem("lawllm_model_name", val);
    checkHealth();
  });

  systemInput.addEventListener("change", () => {
    localStorage.setItem("lawllm_system_prompt", systemInput.value.trim());
  });

  sendBtn.addEventListener("click", askOnce);
  clearBtn.addEventListener("click", () => {
    questionInput.value = "";
    answerBox.textContent = "等待输入问题...";
    latencyText.textContent = "";
    setError("");
    questionInput.focus();
  });

  questionInput.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      askOnce();
    }
  });

  checkHealth();
}

init();
