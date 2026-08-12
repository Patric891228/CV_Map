const form = document.querySelector("#searchForm");
const nameInput = document.querySelector("#nameInput");
const languageButtons = [...document.querySelectorAll(".language-button")];
const statusText = document.querySelector("#statusText");
const resultBody = document.querySelector("#resultBody");
const jsonPreview = document.querySelector("#jsonPreview");
const downloadButton = document.querySelector("#downloadButton");
const voiceActorName = document.querySelector("#voiceActorName");
const workCount = document.querySelector("#workCount");

let activeLanguage = "ja";
let currentData = null;

languageButtons.forEach((button) => {
  button.addEventListener("click", () => {
    activeLanguage = button.dataset.language;
    languageButtons.forEach((item) => item.classList.toggle("active", item === button));
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = nameInput.value.trim();
  if (!name) {
    setStatus("請輸入聲優姓名。", true);
    return;
  }

  setLoading(true);
  setStatus("查詢中，正在讀取 Wikipedia HTML...");

  try {
    const body = new URLSearchParams({ name, language: activeLanguage });
    const response = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8" },
      body,
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "查詢失敗");
    }
    currentData = data;
    renderData(data);
    setStatus(`完成，取得 ${data.works.length} 筆作品角色資料。`);
  } catch (error) {
    currentData = null;
    renderData(null);
    setStatus(error.message, true);
  } finally {
    setLoading(false);
  }
});

downloadButton.addEventListener("click", () => {
  if (!currentData) return;
  const blob = new Blob([JSON.stringify(currentData, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${currentData.voice_actor_id}.json`;
  link.click();
  URL.revokeObjectURL(url);
});

function renderData(data) {
  downloadButton.disabled = !data;
  voiceActorName.textContent = data ? data.voice_actor_name : "-";
  workCount.textContent = data ? data.works.length : "0";
  jsonPreview.textContent = JSON.stringify(
    data || { voice_actor_id: "", voice_actor_name: "", language: "", works: [] },
    null,
    2,
  );

  if (!data || data.works.length === 0) {
    resultBody.innerHTML = '<tr><td colspan="3" class="empty-cell">尚未查詢</td></tr>';
    return;
  }

  resultBody.innerHTML = data.works
    .map((work) => `
      <tr>
        <td>${escapeHtml(work.category)}</td>
        <td>${escapeHtml(work.work_name)}</td>
        <td>${escapeHtml(work.role_name)}</td>
      </tr>
    `)
    .join("");
}

function setStatus(message, isError = false) {
  statusText.textContent = message;
  statusText.classList.toggle("error", isError);
}

function setLoading(isLoading) {
  form.querySelector(".primary-button").disabled = isLoading;
  languageButtons.forEach((button) => {
    button.disabled = isLoading;
  });
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}
