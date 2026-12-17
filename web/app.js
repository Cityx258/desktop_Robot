// mikubot web remote: talks to the robot through the MQTT broker, over WebSockets.
//
// Robot topics (see pi/robot/net.py):
//   robot/NAME/cmd     <- roam | stop | spin | dance | forward | back | left | right
//   robot/NAME/say     <- a phrase, handled as if it had been spoken
//   robot/NAME/status  -> online | offline
//   robot/NAME/state   -> JSON (mode, busy, distance_cm, edge, rssi, heard...)
//   robot/NAME/heard, /answer, /edge, /obstacle -> events for the activity log

"use strict";

const DEFAULTS = {
  host: location.hostname || "localhost",   // the laptop serving this page runs the broker
  port: 9001,
  robot: "mikubot",
  light: "home/robot/light",
};
const settings = { ...DEFAULTS, ...JSON.parse(localStorage.getItem("mikubot-remote") || "{}") };

const DRIVE_REPEAT_MS = 300;   // the robot moves 0.5 s per drive command: repeat faster than that

const $ = (id) => document.getElementById(id);
let client = null;

// ---------------------------------------------------------------------------
// Connection
// ---------------------------------------------------------------------------
function topic(name) {
  return `robot/${settings.robot}/${name}`;
}

function connect() {
  if (client) client.end(true);
  const url = `ws://${settings.host}:${settings.port}`;
  setPill("broker-pill", false, `broker: connecting to ${settings.host}…`);
  client = mqtt.connect(url, {
    clientId: `remote-${Math.random().toString(16).slice(2, 8)}`,
    reconnectPeriod: 2000,
    connectTimeout: 5000,
  });

  client.on("connect", () => {
    setPill("broker-pill", true, "broker: connected");
    client.subscribe([topic("#"), `${settings.light}/state`]);
    log(`Connected to ${url}`);
  });
  client.on("close", () => setPill("broker-pill", false, "broker: disconnected"));
  client.on("error", (err) => log(`Broker error: ${err.message}`, true));
  client.on("message", onMessage);
}

function send(name, payload) {
  if (!client || !client.connected) {
    log("Not connected to the broker", true);
    return;
  }
  client.publish(topic(name), payload, { qos: 1 });
}

// ---------------------------------------------------------------------------
// Messages from the robot
// ---------------------------------------------------------------------------
function onMessage(t, message) {
  const text = message.toString();
  if (t === `${settings.light}/state`) {
    $("light-state").textContent = text;
    return;
  }
  const name = t.slice(topic("").length);
  switch (name) {
    case "status":
      setPill("robot-pill", text === "online", `robot: ${text}`);
      break;
    case "state":
      showState(JSON.parse(text));
      break;
    case "heard":
      log(`Heard: “${text}”`);
      break;
    case "answer":
      $("answer").textContent = text;
      log(`Answer: ${text}`);
      break;
    case "edge":
      log("Table edge! Backing away", true);
      break;
    case "obstacle":
      log(`Obstacle at ${text} cm, turning away`, true);
      break;
  }
}

let roaming = false;
let roamClickedAt = 0;   // the robot reports its mode every 5 s: trust a click for a while
function setRoaming(on, fromClick = false) {
  if (fromClick) roamClickedAt = Date.now();
  else if (Date.now() - roamClickedAt < 6000) return;
  roaming = on;
  const b = $("roam-toggle");
  b.setAttribute("aria-pressed", String(on));
  b.textContent = on ? "Roaming ✓" : "Roam";
  b.title = on ? "Click to stop roaming" : "Click to start roaming";
}

function showState(s) {
  setRoaming(s.mode === "roam");
  $("st-mode").textContent = s.mode === "roam" ? "roaming" : "stopped";
  $("st-busy").textContent = s.busy || (s.moving ? "moving" : "waiting");
  $("st-distance").textContent = s.distance_cm == null ? "–" : `${s.distance_cm} cm`;
  $("st-edge").textContent = s.edge ? "⚠️ no table!" : "on the table";
  $("st-rssi").textContent = s.rssi == null ? "–" : `${s.rssi} dBm`;
  $("st-heard").textContent = s.heard ? `“${s.heard}”` : "–";
}

// ---------------------------------------------------------------------------
// Controls
// ---------------------------------------------------------------------------
document.querySelectorAll("[data-cmd]").forEach((b) =>
  b.addEventListener("click", () => {
    send("cmd", b.dataset.cmd);
    log(`Sent: ${b.dataset.cmd}`);
  })
);

// Roam is a toggle: start roaming, or stop if it's already roaming. The button follows
// the robot's real mode (from its state messages), and flips right away on click.
$("roam-toggle").addEventListener("click", () => {
  const cmd = roaming ? "stop" : "roam";
  send("cmd", cmd);
  log(`Sent: ${cmd}`);
  setRoaming(!roaming, true);
});
// Any other stop also ends roaming.
document.querySelectorAll('[data-cmd="stop"]').forEach((b) => b.addEventListener("click", () => setRoaming(false, true)));

document.querySelectorAll("[data-light]").forEach((b) =>
  b.addEventListener("click", () => {
    if (client && client.connected) client.publish(`${settings.light}/set`, b.dataset.light, { qos: 1 });
    log(`Light ${b.dataset.light}`);
  })
);

function say(text) {
  text = text.trim();
  if (!text) return;
  send("say", text);
  log(`Said: “${text}”`);
  $("answer").textContent = "…";
}
$("say-form").addEventListener("submit", (e) => {
  e.preventDefault();
  say($("say-input").value);
  $("say-input").value = "";
});
document.querySelectorAll("[data-say]").forEach((b) => b.addEventListener("click", () => say(b.dataset.say)));

// Hold-to-drive: send the move now, then keep repeating it until released.
let driveTimer = null;
let driveButton = null;
function startDrive(direction, button) {
  stopDrive();
  driveButton = button;
  if (button) button.classList.add("held");
  send("cmd", direction);
  driveTimer = setInterval(() => send("cmd", direction), DRIVE_REPEAT_MS);
}
function stopDrive() {
  if (!driveTimer) return;
  clearInterval(driveTimer);
  driveTimer = null;
  if (driveButton) driveButton.classList.remove("held");
  driveButton = null;
  send("cmd", "stop");
  setRoaming(false, true);
}
document.querySelectorAll("[data-drive]").forEach((b) => {
  b.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    b.setPointerCapture(e.pointerId);
    startDrive(b.dataset.drive, b);
  });
  b.addEventListener("pointerup", stopDrive);
  b.addEventListener("pointercancel", stopDrive);
  b.addEventListener("contextmenu", (e) => e.preventDefault());   // long press on phones
});

const KEYS = { ArrowUp: "forward", ArrowDown: "back", ArrowLeft: "left", ArrowRight: "right" };
document.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT") return;
  if (KEYS[e.key]) {
    e.preventDefault();
    if (!e.repeat) startDrive(KEYS[e.key], document.querySelector(`[data-drive="${KEYS[e.key]}"]`));
  } else if (e.key === " ") {
    e.preventDefault();
    stopDrive();
    send("cmd", "stop");
  }
});
document.addEventListener("keyup", (e) => {
  if (KEYS[e.key]) stopDrive();
});
window.addEventListener("blur", stopDrive);   // never keep driving after leaving the page

// ---------------------------------------------------------------------------
// Settings, status pills, activity log
// ---------------------------------------------------------------------------
$("set-host").value = settings.host;
$("set-port").value = settings.port;
$("set-robot").value = settings.robot;
$("set-light").value = settings.light;
$("settings-form").addEventListener("submit", (e) => {
  e.preventDefault();
  settings.host = $("set-host").value.trim() || DEFAULTS.host;
  settings.port = Number($("set-port").value) || DEFAULTS.port;
  settings.robot = $("set-robot").value.trim() || DEFAULTS.robot;
  settings.light = $("set-light").value.trim() || DEFAULTS.light;
  localStorage.setItem("mikubot-remote", JSON.stringify(settings));
  // Floating music notes in the background, like JamTyper.
(function floatingNotes() {
  const glyphs = ["♪", "♫", "♩", "♬"];
  const box = $("notes");
  for (let i = 0; i < 14; i++) {
    const n = document.createElement("span");
    n.className = "note";
    n.textContent = glyphs[i % glyphs.length];
    n.style.left = `${Math.random() * 100}%`;
    n.style.setProperty("--size", `${16 + Math.random() * 22}px`);
    n.style.setProperty("--dur", `${14 + Math.random() * 16}s`);
    n.style.setProperty("--delay", `${-Math.random() * 30}s`);
    n.style.setProperty("--sway", `${(Math.random() - 0.5) * 120}px`);
    n.style.setProperty("--alpha", `${0.12 + Math.random() * 0.2}`);
    box.append(n);
  }
})();

connect();
});

function setPill(id, on, text) {
  const pill = $(id);
  pill.textContent = text;
  pill.classList.toggle("on", on);
  pill.classList.toggle("off", !on);
}

function log(text, warn = false) {
  const li = document.createElement("li");
  const time = document.createElement("time");
  time.textContent = new Date().toLocaleTimeString();
  li.append(time, text);
  if (warn) li.classList.add("warn");
  $("log").prepend(li);
  while ($("log").children.length > 100) $("log").lastChild.remove();
}

// Floating music notes in the background, like JamTyper.
(function floatingNotes() {
  const glyphs = ["♪", "♫", "♩", "♬"];
  const box = $("notes");
  for (let i = 0; i < 14; i++) {
    const n = document.createElement("span");
    n.className = "note";
    n.textContent = glyphs[i % glyphs.length];
    n.style.left = `${Math.random() * 100}%`;
    n.style.setProperty("--size", `${16 + Math.random() * 22}px`);
    n.style.setProperty("--dur", `${14 + Math.random() * 16}s`);
    n.style.setProperty("--delay", `${-Math.random() * 30}s`);
    n.style.setProperty("--sway", `${(Math.random() - 0.5) * 120}px`);
    n.style.setProperty("--alpha", `${0.12 + Math.random() * 0.2}`);
    box.append(n);
  }
})();

connect();
