const auth = document.querySelector("#auth");
const workspace = document.querySelector("#workspace");
const chat = document.querySelector("#chat");
const history = document.querySelector("#history");
const statusLine = document.querySelector("#status");
const channels = {shorts: "쇼츠", instagram: "인스타그램", x: "X"};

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

function showTurn(turn) {
  const card = document.createElement("article");
  const title = document.createElement("strong");
  title.textContent = channels[turn.channel];
  const question = document.createElement("p");
  question.textContent = turn.question;
  const answer = document.createElement("p");
  answer.textContent = turn.answer;
  card.append(title, question, answer);
  history.prepend(card);
}

async function refresh() {
  try {
    const me = await api("/api/me");
    document.querySelector("#account").textContent = me.username + (me.mode === "demo" ? " · 데모 모드" : "");
    const turns = await api("/api/me/chats");
    history.replaceChildren();
    turns.forEach(showTurn);
    workspace.hidden = false;
    auth.hidden = true;
  } catch (error) {
    workspace.hidden = true;
    history.replaceChildren();
    auth.hidden = false;
    if (error.status !== 401) statusLine.textContent = error.message;
  }
}

async function submit(form, work) {
  const buttons = form.querySelectorAll("button");
  buttons.forEach(button => button.disabled = true);
  statusLine.textContent = "처리 중입니다.";
  try {
    statusLine.textContent = (await work()) || "";
  } catch (error) {
    if (form === chat && error.status === 401) await refresh();
    statusLine.textContent = error.message;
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
    auth.reset();
    await refresh();
  });
});

chat.addEventListener("submit", event => {
  event.preventDefault();
  submit(chat, async () => {
    showTurn(await api("/api/chat", Object.fromEntries(new FormData(chat))));
    chat.elements.question.value = "";
    return "초안을 만들었습니다.";
  });
});

document.querySelector("#logout").addEventListener("click", async () => {
  try {
    await api("/api/logout", {});
    chat.reset();
    statusLine.textContent = "";
    await refresh();
  } catch (error) {
    statusLine.textContent = error.message;
  }
});

refresh();
