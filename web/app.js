async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  return res.json();
}

async function apiText(path) {
  const res = await fetch(path);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  return res.text();
}

const el = (id) => document.getElementById(id);

function selectedSources(containerEl) {
  return Array.from(containerEl.querySelectorAll('input[name="sources"]:checked')).map((i) => i.value);
}

function fmtTime(iso) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

function renderItems(items) {
  const box = el("items");
  box.innerHTML = "";

  if (!items.length) {
    box.innerHTML = `<div class="item"><div class="title">暂无数据</div><div class="meta">请先点击“开始抓取”</div></div>`;
    return;
  }

  for (const it of items) {
    const div = document.createElement("div");
    div.className = "item";
    div.onclick = () => loadDetail(it.id);
    div.innerHTML = `
      <div class="title">${escapeHtml(it.title || it.url)}</div>
      <div class="meta">
        <span class="badge">${escapeHtml(it.source)}</span>
        <span>${escapeHtml(fmtTime(it.crawled_at || it.discovered_at))}</span>
      </div>
    `;
    box.appendChild(div);
  }
}

function escapeHtml(s) {
  return String(s || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function renderDetail(data) {
  const d = el("detail");
  if (!data) {
    d.classList.add("empty");
    d.textContent = "选择左侧条目查看";
    return;
  }
  d.classList.remove("empty");

  const images = (data.images || []).map((src) => `<img src="${src}" loading="lazy" />`).join("");
  const md = data.markdown_zh || data.markdown || "";

  d.innerHTML = `
    <h2>${escapeHtml(data.title || data.url)}</h2>
    <div class="meta">
      <span class="badge">${escapeHtml(data.source)}</span>
      <span>${escapeHtml(fmtTime(data.crawled_at || data.discovered_at))}</span>
      <span class="badge">${data.has_translation ? "ZH" : "EN"}</span>
    </div>
    <div class="actions">
      <a href="${escapeHtml(data.url)}" target="_blank" rel="noreferrer">打开原文</a>
      <a href="/api/items/${escapeHtml(data.id)}/content?lang=en" target="_blank" rel="noreferrer">查看 EN</a>
      <a href="/api/items/${escapeHtml(data.id)}/content?lang=zh" target="_blank" rel="noreferrer">查看 ZH</a>
    </div>
    ${images ? `<div>${images}</div>` : ""}
    <pre>${escapeHtml(md)}</pre>
  `;
}

async function loadSources() {
  const data = await api("/api/sources");
  const box = el("sources");
  box.innerHTML = "";
  for (const s of data.sources) {
    const label = document.createElement("label");
    label.className = "checkbox";

    const input = document.createElement("input");
    input.type = "checkbox";
    input.name = "sources";
    input.value = s.id;
    input.checked = Boolean(s.enabled_by_default);

    label.appendChild(input);
    label.appendChild(document.createTextNode(s.name));
    box.appendChild(label);
  }
}

async function refreshItems() {
  const q = el("q").value || "";
  const data = await api(`/api/items?q=${encodeURIComponent(q)}`);
  renderItems(data.items);
}

async function loadDetail(id) {
  const data = await api(`/api/items/${encodeURIComponent(id)}`);
  renderDetail(data);
}

function showJob(text) {
  const box = el("jobBox");
  box.innerHTML = text;
  box.classList.remove("hidden");
}

function hideJob() {
  el("jobBox").classList.add("hidden");
  el("jobLog").classList.add("hidden");
}

function showJobLog(text) {
  const box = el("jobLog");
  box.textContent = text || "";
  box.classList.remove("hidden");
}

function renderJob(jobId, job) {
  const pct = job.total ? Math.round((job.done / job.total) * 100) : 0;
  const stage = job.stage ? escapeHtml(job.stage) : "-";
  const curTitle = job.current_title ? escapeHtml(job.current_title) : "";
  const curUrl = job.current_url ? escapeHtml(job.current_url) : "";
  const curSource = job.current_source ? escapeHtml(job.current_source) : "";
  const err = job.last_error ? `<div>错误：${escapeHtml(job.last_error)}</div>` : "";

  return `
    <div>任务：${escapeHtml(job.status)} · 进度：${job.done}/${job.total} (${pct}%) · 新增：${job.created} · 跳过：${job.skipped} · 失败：${job.failed} · 已翻译：${job.translated || 0}</div>
    <div>阶段：${stage}${curSource ? ` · 来源：${curSource}` : ""}</div>
    ${curTitle ? `<div>当前：${curTitle}</div>` : ""}
    ${curUrl ? `<div>URL：<a href="${curUrl}" target="_blank" rel="noreferrer">${curUrl}</a></div>` : ""}
    <div><a href="/api/jobs/${escapeHtml(jobId)}/log" target="_blank" rel="noreferrer">打开任务日志</a></div>
    ${err}
  `;
}

async function pollJob(jobId) {
  while (true) {
    const job = await api(`/api/jobs/${encodeURIComponent(jobId)}`);
    showJob(renderJob(jobId, job));
    try {
      const log = await apiText(`/api/jobs/${encodeURIComponent(jobId)}/log?tail=200`);
      showJobLog(log);
    } catch {
      // ignore
    }
    if (job.status === "completed" || job.status === "failed") break;
    await new Promise((r) => setTimeout(r, 1200));
  }
  await refreshItems();
}

async function startCrawl() {
  const sources = selectedSources(el("sources"));
  if (!sources.length) {
    showJob("请至少选择一个来源");
    el("jobLog").classList.add("hidden");
    return;
  }

  const btn = el("crawlBtn");
  btn.disabled = true;
  try {
    const body = {
      sources,
      limit_per_source: Number(el("limit").value || 5),
      translate: el("translate").checked,
      force: el("force").checked,
    };
    const job = await api("/api/crawl", { method: "POST", body: JSON.stringify(body) });
    showJob(`任务已创建：${escapeHtml(job.job_id)}（queued）`);
    await pollJob(job.job_id);
  } catch (e) {
    showJob(`启动失败：${escapeHtml(e.message || e)}`);
  } finally {
    btn.disabled = false;
  }
}

function wire() {
  el("crawlBtn").onclick = startCrawl;
  el("refreshBtn").onclick = refreshItems;
  el("q").addEventListener("keydown", (e) => {
    if (e.key === "Enter") refreshItems();
  });
}

(async function main() {
  wire();
  await loadSources();
  await refreshItems();
  hideJob();
})();
