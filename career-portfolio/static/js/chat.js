const history = [];
const log = document.getElementById("chat-log");
const input = document.getElementById("chat-input");
const micBtn = document.getElementById("mic-btn");

function addMsg(who, text) {
  const div = document.createElement("div");
  div.className = who === "user" ? "msg user" : "msg bot";
  div.textContent = text;            // textContent, never innerHTML: blocks XSS
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
}

async function send(text) {
  if (!text.trim()) return;
  addMsg("user", text);
  let reply;
  try {
    const res = await fetch("/api/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ history, message: text }),
    });
    const data = await res.json();
    reply = res.ok ? data.reply
          : res.status === 429 ? "Too many questions, please wait a minute."
          : "Sorry, something went wrong. Please try again.";
  } catch (e) {
    reply = "Sorry, I could not reach the server.";
  }
  addMsg("bot", reply);
  history.push({ role: "user", content: text }, { role: "assistant", content: reply });
  speak(reply);
}

function speak(text) {
  if (!document.getElementById("voice-toggle").checked || !window.speechSynthesis) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = "en-IN";
  speechSynthesis.speak(u);
}

const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SR) {
  const rec = new SR();
  rec.lang = "en-IN";
  rec.interimResults = false;
  rec.addEventListener("result", (e) => send(e.results[0][0].transcript));
  rec.addEventListener("end", () => micBtn.classList.remove("listening"));
  micBtn.addEventListener("click", () => { micBtn.classList.add("listening"); rec.start(); });
} else {
  micBtn.hidden = true;               // voice input only where the browser supports it
}

document.getElementById("chat-form").addEventListener("submit", (e) => {
  e.preventDefault(); send(input.value); input.value = "";
});
document.querySelectorAll(".chip").forEach((b) => b.addEventListener("click", () => send(b.textContent)));
