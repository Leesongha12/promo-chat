const auth = document.querySelector("#auth");
const workspace = document.querySelector("#workspace");
const chat = document.querySelector("#chat");
const history = document.querySelector("#history");
const historyPanel = document.querySelector("#history-panel");
const worksPanel = document.querySelector("#works-panel");
const statusLine = document.querySelector("#status");
const channels = {shorts: "쇼츠", instagram: "인스타그램", x: "X", report: "작품 리포트"};
const synopsisFile = document.querySelector("#synopsis-file");
const synopsisUpload = document.querySelector("#synopsis-upload");
const fileStatus = document.querySelector("#file-status");
const questionInput = chat.elements.question;
const workForm = document.querySelector("#work-form");
const workStatus = document.querySelector("#work-status");
const workPicker = document.querySelector("#work-picker");
let works = [];
let loadingFile = false;

function showPage() {
  const path = window.location.pathname;
  worksPanel.hidden = path !== "/" && path !== "/works";
  chat.hidden = path !== "/" && path !== "/chat";
  historyPanel.hidden = path !== "/" && path !== "/history";
  if (path === "/works") worksPanel.open = true;

  document.querySelectorAll(".workspace-nav a").forEach(link => {
    if (link.pathname === path) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
}

function showWorks(items) {
  works = items;
  workPicker.replaceChildren(...items.map(work => new Option(work.title, work.id)));
  document.querySelector("#saved-works").hidden = items.length === 0;
}

function updateComposer() {
  const isReport = chat.elements.channel.value === "report";
  document.querySelector("#composer-title").textContent = isReport ? "작품 홍보 리포트" : "홍보 초안 만들기";
  synopsisUpload.hidden = !isReport;
  document.querySelector("#report-note").hidden = !isReport;
  document.querySelector("#question-label").textContent = isReport
    ? "시놉시스 또는 작품 소개" : "작품 소개 또는 수정 요청";
  document.querySelector("#generate-label").textContent = isReport ? "리포트 만들기" : "초안 만들기";
  questionInput.maxLength = isReport ? 12000 : 3000;
  questionInput.placeholder = isReport
    ? "주인공, 주요 사건, 작품의 분위기를 적거나 시놉시스 파일을 불러오세요."
    : "예: 달빛 도서관을 지키는 사서 이야기예요. 결말 없이 홍보 초안을 써 주세요.";
  questionInput.setCustomValidity(questionInput.value.length > questionInput.maxLength
    ? "홍보 초안 요청은 3,000자 이내로 줄여 주세요." : "");
}
// 같은 입력 화면에서 리포트와 채널별 초안의 안내·길이 제한을 바꾼다.

async function readSynopsis(file, kind) {
  if (["txt", "md"].includes(kind)) {
    try {
      return {text: new TextDecoder("utf-8", {fatal: true}).decode(await file.arrayBuffer()).trim()};
    } catch {
      throw new Error("텍스트 파일을 UTF-8로 저장한 뒤 다시 선택해 주세요.");
    }
  }

  const response = await fetch(`/api/synopsis/extract?format=${kind}`, {
    method: "POST",
    headers: {"Content-Type": "application/octet-stream"},
    body: file,
  });
  if (response.status === 404) {
    throw new Error("현재 서버에서는 문서 업로드를 사용할 수 없습니다. 최신 버전의 작업실을 열어 주세요.");
  }
  if (response.status === 413) {
    throw new Error("문서는 25MB 이하만 불러올 수 있습니다.");
  }
  const result = await response.json().catch(() => null);
  if (!response.ok || !result) {
    throw new Error(typeof result?.detail === "string" ? result.detail : "문서 본문을 읽지 못했습니다.");
  }
  return result;
}
// 텍스트 파일은 브라우저에서 읽고 한글·워드 문서는 서버에서 본문만 추출한다.

async function loadSynopsis() {
  const file = synopsisFile.files[0];
  if (!file) return;

  loadingFile = true;
  fileStatus.textContent = "시놉시스 파일을 불러오는 중입니다.";
  try {
    const kind = file.name.split(".").pop().toLowerCase();
    if (!["hwp", "hwpx", "docx", "txt", "md"].includes(kind) || file.size > 25 * 1024 * 1024) {
      throw new Error("25MB 이하의 HWP, HWPX, DOCX, TXT 또는 MD 파일을 선택해 주세요.");
    }
    const {text, truncated} = await readSynopsis(file, kind);
    if (!text) throw new Error("문서에서 읽을 본문 글자를 찾지 못했습니다.");
    if (synopsisFile.files[0] !== file || chat.elements.channel.value !== "report") return;
    questionInput.value = text.slice(0, 12000);
    updateComposer();
    fileStatus.textContent = truncated || text.length > 12000
      ? "앞부분 12,000자만 불러왔습니다. 분석할 내용을 입력칸에서 확인해 주세요."
      : "시놉시스를 불러왔습니다. 입력칸에서 내용을 확인해 주세요.";
    questionInput.focus();
  } catch (error) {
    if (synopsisFile.files[0] === file) fileStatus.textContent = error.message;
  } finally {
    if (synopsisFile.files[0] === file) synopsisFile.value = "";
    loadingFile = Boolean(synopsisFile.files.length);
  }
}
// 파일에서 읽은 내용을 확인하고 편집할 수 있게 입력창에 넣는다.

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) {
    throw Object.assign(new Error(typeof data.detail === "string" ? data.detail : "입력값을 확인해 주세요."), {status: response.status});
  }
  return data;
}

function reportAnswer(text) {
  const report = document.createElement("div");
  report.className = "report-answer";
  const blocks = text.split(/^##\s+([^\r\n]+)\r?\n/gm);
  if (blocks[0].trim()) {
    const intro = document.createElement("p");
    intro.textContent = blocks[0].trim();
    report.append(intro);
  }
  for (let index = 1; index < blocks.length; index += 2) {
    const section = document.createElement("section");
    const title = document.createElement("h3");
    const content = document.createElement("p");
    title.textContent = blocks[index].trim();
    content.textContent = blocks[index + 1].trim();
    section.append(title, content);
    report.append(section);
  }
  return report;
}
// 제목만 분리해 읽기 쉽게 표시하고 나머지 답변은 일반 텍스트로 출력한다.

function showTurn(turn) {
  const card = document.createElement("article");
  const title = document.createElement("strong");
  title.textContent = channels[turn.channel];
  const question = document.createElement("p");
  question.className = "turn-question";
  question.textContent = turn.question;
  const answer = turn.channel === "report" ? reportAnswer(turn.answer) : document.createElement("p");
  if (turn.channel !== "report") answer.textContent = turn.answer;
  if (turn.channel === "report") {
    const source = document.createElement("details");
    const label = document.createElement("summary");
    label.textContent = "입력한 시놉시스 보기";
    source.append(label, question);
    card.append(title, answer, source);
  } else {
    card.append(title, question, answer);
  }
  history.prepend(card);
}

async function refresh({afterLogin = false} = {}) {
  let me;
  try {
    me = await api("/api/me");
  } catch (error) {
    workspace.hidden = true;
    history.replaceChildren();
    showWorks([]);
    workForm.reset();
    workStatus.textContent = "";
    auth.hidden = false;
    auth.after(statusLine);
    const message = error.status === 401
      ? "로그인 세션을 확인할 수 없습니다. 공개 작업실의 HTTPS 주소에서 쿠키를 허용한 뒤 다시 로그인해 주세요."
      : "로그인 상태를 확인하지 못했습니다. 잠시 후 다시 시도해 주세요.";
    if (afterLogin) throw new Error(message);
    if (error.status !== 401) statusLine.textContent = message;
    return "";
  }

  document.querySelector("#account").textContent = me.username + (me.mode === "demo" ? " · 데모 모드" : "");
  document.querySelector("#report-note").textContent = me.mode === "demo"
    ? "데모 모드에서는 시놉시스를 분석하지 않고 리포트 형식 예시를 보여줘요. 예시는 내 대화 기록에 저장돼요."
    : "분석을 요청하면 입력한 글이 AI로 전송되고, 결과와 함께 내 대화 기록에 저장돼요.";
  workspace.hidden = false;
  chat.after(statusLine);
  auth.hidden = true;

  const [turns, items] = await Promise.allSettled([
    api("/api/me/chats"),
    api("/api/me/works"),
  ]);
  history.replaceChildren();
  if (turns.status === "fulfilled") turns.value.forEach(showTurn);
  showWorks(items.status === "fulfilled" ? items.value : []);
  const message = turns.status === "rejected" || items.status === "rejected"
    ? "작업실을 열었지만 일부 기록을 불러오지 못했습니다. 새로고침해 주세요."
    : "";
  if (!afterLogin) statusLine.textContent = message;
  return message;
}

async function submit(form, work, status = statusLine) {
  const buttons = form.querySelectorAll("button");
  buttons.forEach(button => button.disabled = true);
  status.textContent = "처리 중입니다.";
  try {
    status.textContent = (await work()) || "";
  } catch (error) {
    if (form !== auth && error.status === 401) {
      await refresh();
      statusLine.textContent = error.message;
    } else {
      status.textContent = error.message;
    }
  } finally {
    buttons.forEach(button => button.disabled = false);
  }
}

auth.addEventListener("submit", event => {
  event.preventDefault();
  submit(auth, async () => {
    const action = event.submitter?.value || "login";
    await api("/api/" + action, Object.fromEntries(new FormData(auth)));
    if (action === "register") return "가입했습니다. 같은 아이디와 비밀번호로 로그인해 주세요.";
    auth.elements.password.value = "";
    const message = await refresh({afterLogin: true});
    auth.reset();
    return message;
  });
});

workForm.addEventListener("submit", event => {
  event.preventDefault();
  submit(workForm, async () => {
    const request = Object.fromEntries(new FormData(workForm));
    request.title = request.title.trim();
    request.synopsis = request.synopsis.trim();
    if (!request.title || !request.synopsis) throw new Error("작품 제목과 시놉시스를 입력해 주세요.");
    const work = await api("/api/me/works", request);
    showWorks([work, ...works]);
    workForm.reset();
    return "작품을 등록했습니다.";
  }, workStatus);
});

document.querySelector("#use-work").addEventListener("click", () => {
  const work = works.find(item => String(item.id) === workPicker.value);
  if (!work) return;
  if (questionInput.value && questionInput.value !== work.synopsis &&
      !window.confirm("리포트 입력칸의 글을 등록한 작품의 시놉시스로 바꿀까요?")) return;
  if (chat.hidden) {
    window.history.pushState(null, "", "/chat");
    showPage();
  }
  synopsisFile.value = "";
  fileStatus.textContent = "";
  chat.elements.channel.value = "report";
  questionInput.value = work.synopsis;
  updateComposer();
  questionInput.focus();
});

chat.addEventListener("change", event => {
  if (event.target.name === "channel") updateComposer();
});
questionInput.addEventListener("input", updateComposer);
synopsisFile.addEventListener("change", loadSynopsis);
synopsisUpload.addEventListener("dragover", event => {
  if (event.dataTransfer.types.includes("Files")) event.preventDefault();
});
synopsisUpload.addEventListener("drop", event => {
  event.preventDefault();
  if (!event.dataTransfer.files.length) return;
  if (event.dataTransfer.files.length !== 1) {
    fileStatus.textContent = "시놉시스 파일을 한 번에 하나만 놓아 주세요.";
    return;
  }
  synopsisFile.files = event.dataTransfer.files;
  loadSynopsis();
});
// 파일 선택 창이 불편하면 같은 영역에 파일을 끌어서 불러올 수 있다.


chat.addEventListener("submit", event => {
  event.preventDefault();
  if (loadingFile) {
    statusLine.textContent = "시놉시스 파일을 불러오는 중입니다.";
    return;
  }
  const request = Object.fromEntries(new FormData(chat));
  submit(chat, async () => {
    showTurn(await api("/api/chat", request));
    if (questionInput.value === request.question) questionInput.value = "";
    updateComposer();
    return request.channel === "report" ? "작품 리포트를 만들었습니다." : "초안을 만들었습니다.";
  });
});

document.querySelector("#logout").addEventListener("click", async () => {
  try {
    await api("/api/logout", {});
    chat.reset();
    fileStatus.textContent = "";
    updateComposer();
    statusLine.textContent = "";
    await refresh();
  } catch (error) {
    statusLine.textContent = error.message;
  }
});

window.addEventListener("popstate", showPage);
showPage();
updateComposer();
refresh();
