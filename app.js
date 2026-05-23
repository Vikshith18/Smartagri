const channel = "BroadcastChannel" in window ? new BroadcastChannel("pulseboard-room") : null;
const sessionId = crypto.randomUUID();
const palette = ["#146c5a", "#2864c8", "#e24d3d", "#8d5d13", "#613a9a"];
const names = ["Vikshith", "Aarav", "Mira", "Dev", "Nisha", "Kabir"];
const taskIdeas = [
  "Review production metrics",
  "Prepare release checklist",
  "Triage customer feedback",
  "Verify payment webhook",
  "Publish status update",
  "Sync design changes"
];

const state = {
  people: new Map(),
  tasks: JSON.parse(localStorage.getItem("pulseboard.tasks") || "[]"),
  messages: JSON.parse(localStorage.getItem("pulseboard.messages") || "[]"),
  events: Array.from({ length: 18 }, () => Math.floor(Math.random() * 32) + 8),
  eventTimestamps: []
};

const els = {
  nameInput: document.querySelector("#nameInput"),
  statusSelect: document.querySelector("#statusSelect"),
  onlineCount: document.querySelector("#onlineCount"),
  throughput: document.querySelector("#throughput"),
  taskCount: document.querySelector("#taskCount"),
  latency: document.querySelector("#latency"),
  taskForm: document.querySelector("#taskForm"),
  taskInput: document.querySelector("#taskInput"),
  taskList: document.querySelector("#taskList"),
  seedTaskBtn: document.querySelector("#seedTaskBtn"),
  messageForm: document.querySelector("#messageForm"),
  messageInput: document.querySelector("#messageInput"),
  messageList: document.querySelector("#messageList"),
  clearBtn: document.querySelector("#clearBtn"),
  presenceList: document.querySelector("#presenceList"),
  signalChart: document.querySelector("#signalChart")
};

const me = {
  id: sessionId,
  name: localStorage.getItem("pulseboard.name") || names[Math.floor(Math.random() * names.length)],
  status: localStorage.getItem("pulseboard.status") || "building",
  color: palette[Math.floor(Math.random() * palette.length)],
  lastSeen: Date.now()
};

els.nameInput.value = me.name;
els.statusSelect.value = me.status;
state.people.set(me.id, me);

function save() {
  localStorage.setItem("pulseboard.tasks", JSON.stringify(state.tasks.slice(0, 40)));
  localStorage.setItem("pulseboard.messages", JSON.stringify(state.messages.slice(-60)));
}

function publish(type, payload = {}) {
  const event = { type, payload, from: sessionId, sentAt: performance.now() };
  registerEvent();
  channel?.postMessage(event);
  window.dispatchEvent(new CustomEvent("pulseboard-local", { detail: event }));
}

function receive(event) {
  const { type, payload, from, sentAt } = event;
  if (from === sessionId) return;

  if (type === "presence") {
    state.people.set(payload.id, { ...payload, lastSeen: Date.now() });
  }

  if (type === "task:add" && !state.tasks.some((task) => task.id === payload.id)) {
    state.tasks.unshift(payload);
  }

  if (type === "task:toggle") {
    state.tasks = state.tasks.map((task) => task.id === payload.id ? { ...task, done: payload.done } : task);
  }

  if (type === "message:add" && !state.messages.some((message) => message.id === payload.id)) {
    state.messages.push(payload);
  }

  if (type === "messages:clear") {
    state.messages = [];
  }

  registerEvent();
  els.latency.textContent = `${Math.max(4, Math.round(performance.now() - sentAt))}ms`;
  save();
  render();
}

function registerEvent() {
  const now = Date.now();
  state.eventTimestamps.push(now);
  state.eventTimestamps = state.eventTimestamps.filter((time) => now - time < 60000);
}

function addTask(title) {
  const task = {
    id: crypto.randomUUID(),
    title,
    done: false,
    author: me.name,
    createdAt: Date.now()
  };
  state.tasks.unshift(task);
  publish("task:add", task);
  save();
  render();
}

function addMessage(text) {
  const message = {
    id: crypto.randomUUID(),
    text,
    author: me.name,
    authorId: me.id,
    color: me.color,
    createdAt: Date.now()
  };
  state.messages.push(message);
  publish("message:add", message);
  save();
  render();
}

function timeLabel(timestamp) {
  return new Intl.DateTimeFormat("en", { hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(timestamp);
}

function cleanPresence() {
  const now = Date.now();
  for (const [id, person] of state.people) {
    if (id !== sessionId && now - person.lastSeen > 9000) {
      state.people.delete(id);
    }
  }
}

function renderTasks() {
  els.taskCount.textContent = state.tasks.filter((task) => !task.done).length;

  if (!state.tasks.length) {
    els.taskList.innerHTML = `<div class="empty-state">No shared tasks yet. Add one to start the room.</div>`;
    return;
  }

  els.taskList.innerHTML = state.tasks.map((task) => `
    <article class="task-item ${task.done ? "done" : ""}">
      <button type="button" data-task-toggle="${task.id}" title="${task.done ? "Reopen task" : "Complete task"}">
        ${task.done ? "OK" : ""}
      </button>
      <div>
        <strong>${escapeHtml(task.title)}</strong>
        <div class="task-meta">${escapeHtml(task.author)} - ${timeLabel(task.createdAt)}</div>
      </div>
      <span class="task-meta">${task.done ? "Done" : "Open"}</span>
    </article>
  `).join("");
}

function renderMessages() {
  if (!state.messages.length) {
    els.messageList.innerHTML = `<div class="empty-state">Messages from every open tab appear here instantly.</div>`;
    return;
  }

  els.messageList.innerHTML = state.messages.slice(-40).map((message) => `
    <article class="message ${message.authorId === me.id ? "mine" : ""}">
      <div class="message-meta">
        <strong style="color:${message.color}">${escapeHtml(message.author)}</strong>
        - ${timeLabel(message.createdAt)}
      </div>
      <div>${escapeHtml(message.text)}</div>
    </article>
  `).join("");
  els.messageList.scrollTop = els.messageList.scrollHeight;
}

function renderPresence() {
  cleanPresence();
  const people = [...state.people.values()].sort((a, b) => a.name.localeCompare(b.name));
  els.onlineCount.textContent = people.length;
  els.presenceList.innerHTML = people.map((person) => `
    <article class="presence-card">
      <span class="avatar" style="background:${person.color}">${escapeHtml(person.name.at(0).toUpperCase())}</span>
      <div>
        <strong>${escapeHtml(person.name)}${person.id === sessionId ? " (you)" : ""}</strong>
        <small>${escapeHtml(person.status)} - live now</small>
      </div>
    </article>
  `).join("");
}

function renderSignals() {
  els.throughput.textContent = state.eventTimestamps.length;
  els.signalChart.innerHTML = state.events.map((value) => {
    const height = Math.max(12, Math.min(100, value));
    return `<span class="bar" style="height:${height}%"></span>`;
  }).join("");
}

function render() {
  renderTasks();
  renderMessages();
  renderPresence();
  renderSignals();
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "\"": "&quot;",
    "'": "&#039;"
  })[char]);
}

els.taskForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const title = els.taskInput.value.trim();
  if (!title) return;
  addTask(title);
  els.taskInput.value = "";
});

els.seedTaskBtn.addEventListener("click", () => {
  addTask(taskIdeas[Math.floor(Math.random() * taskIdeas.length)]);
});

els.taskList.addEventListener("click", (event) => {
  const button = event.target.closest("[data-task-toggle]");
  if (!button) return;
  const id = button.dataset.taskToggle;
  const task = state.tasks.find((item) => item.id === id);
  if (!task) return;
  task.done = !task.done;
  publish("task:toggle", { id, done: task.done });
  save();
  render();
});

els.messageForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = els.messageInput.value.trim();
  if (!text) return;
  addMessage(text);
  els.messageInput.value = "";
});

els.clearBtn.addEventListener("click", () => {
  state.messages = [];
  publish("messages:clear");
  save();
  render();
});

els.nameInput.addEventListener("input", () => {
  me.name = els.nameInput.value.trim() || "Anonymous";
  localStorage.setItem("pulseboard.name", me.name);
  publish("presence", me);
  render();
});

els.statusSelect.addEventListener("change", () => {
  me.status = els.statusSelect.value;
  localStorage.setItem("pulseboard.status", me.status);
  publish("presence", me);
  render();
});

channel?.addEventListener("message", (event) => receive(event.data));
window.addEventListener("pulseboard-local", (event) => receive(event.detail));
window.addEventListener("storage", () => {
  state.tasks = JSON.parse(localStorage.getItem("pulseboard.tasks") || "[]");
  state.messages = JSON.parse(localStorage.getItem("pulseboard.messages") || "[]");
  render();
});

setInterval(() => {
  me.lastSeen = Date.now();
  publish("presence", me);
  renderPresence();
}, 2500);

setInterval(() => {
  const next = Math.floor(Math.random() * 80) + state.eventTimestamps.length * 4 + 10;
  state.events = [...state.events.slice(1), next];
  renderSignals();
}, 1200);

if (!state.messages.length) {
  addMessage("Room is live. Open this file in another tab to see real-time sync.");
}

publish("presence", me);
render();
