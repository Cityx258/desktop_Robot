// mikubot web remote: talks to the robot through the MQTT broker, over WebSockets.
//
// Robot topics (see pi/robot/net.py):
//   robot/NAME/cmd     <- roam | stop | spin | dance | forward | back | left | right
//                         | forward-left | forward-right | back-left | back-right
//                         | sing [song title] | sing-done
//   robot/NAME/say     <- a phrase, handled as if it had been spoken
//   robot/NAME/status  -> online | offline
//   robot/NAME/state   -> JSON (mode, busy, distance_cm, edge, rssi, heard...)
//   robot/NAME/heard, /answer, /edge, /obstacle -> events for the activity log
//   robot/NAME/screen  -> the OLED picture: 1024 bytes, 1 bit per pixel, 128x64
//   robot/NAME/song    -> JSON {title, by, youtube, seconds, started} while singing, "" after
//                         (this page plays it; "sing-done" on cmd when the video ends)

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
  if (t === topic("screen")) {
    drawScreen(message);
    return;
  }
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
    case "song":
      if (text) playSong(JSON.parse(text));
      else stopSong();
      break;
  }
}

// ---------------------------------------------------------------------------
// Songs: the robot dances, this page plays the official video (YouTube IFrame API)
// ---------------------------------------------------------------------------
let player = null;          // YT.Player, made on the first song
let ytReady = false;
let pendingSong = null;     // a song that arrived before the YouTube API loaded
let songId = null;

window.onYouTubeIframeAPIReady = () => {
  ytReady = true;
  if (pendingSong) playSong(pendingSong);
};

function playSong(song) {
  // Join in where the robot is (the song topic is retained, so a page opened mid-song
  // catches up); skip a song that's already over.
  const elapsed = Date.now() / 1000 - song.started;
  if (elapsed > song.seconds) return;
  const start = elapsed > 3 ? Math.floor(elapsed) : 0;
  $("song-title").textContent = `♫ Singing: ${song.title} by ${song.by}`;
  $("player-box").hidden = false;
  if (songId !== song.youtube) log(`Singing ${song.title} by ${song.by}`);
  songId = song.youtube;
  if (!ytReady) {
    pendingSong = song;
    return;
  }
  pendingSong = null;
  if (player) {
    player.loadVideoById({ videoId: song.youtube, startSeconds: start });
  } else {
    player = new YT.Player("player", {
      videoId: song.youtube,
      playerVars: { autoplay: 1, start, playsinline: 1, rel: 0 },
      events: {
        onReady: (e) => e.target.playVideo(),
        onStateChange: (e) => {
          if (e.data === YT.PlayerState.PLAYING) $("tap-to-play").hidden = true;
          if (e.data === YT.PlayerState.ENDED && songId) send("cmd", "sing-done");
        },
      },
    });
  }
  // Browsers may block sound that starts without a click on the page: offer a button.
  setTimeout(() => {
    const state = player && player.getPlayerState ? player.getPlayerState() : -1;
    if (songId && state !== YT.PlayerState.PLAYING && state !== YT.PlayerState.BUFFERING) {
      $("tap-to-play").hidden = false;
    }
  }, 2500);
}

function stopSong() {
  pendingSong = null;
  if (songId) log("Song over");
  songId = null;
  if (player && player.stopVideo) player.stopVideo();
  $("player-box").hidden = true;
  $("tap-to-play").hidden = true;
  $("song-title").textContent = "Not singing. Say “sing”, or pick a song:";
}

$("tap-to-play").addEventListener("click", () => {
  if (player) player.playVideo();
  $("tap-to-play").hidden = true;
});

// The robot's OLED: 128x64, 1 bit per pixel, rows of 16 bytes, high bit = leftmost pixel.
const screen = $("screen").getContext("2d");
const screenPixels = screen.createImageData(128, 64);
const LIT = [214, 255, 250];   // pale teal-white, like the real OLED
function drawScreen(bytes) {
  if (bytes.length !== 1024) return;
  const px = screenPixels.data;
  for (let y = 0; y < 64; y++) {
    for (let x = 0; x < 128; x++) {
      const on = (bytes[y * 16 + (x >> 3)] >> (7 - (x & 7))) & 1;
      const i = (y * 128 + x) * 4;
      px[i] = on ? LIT[0] : 0;
      px[i + 1] = on ? LIT[1] : 0;
      px[i + 2] = on ? LIT[2] : 0;
      px[i + 3] = 255;
    }
  }
  screen.putImageData(screenPixels, 0, 0);
  $("screen-wait").hidden = true;
}

function showState(s) {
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

// Hold-to-drive. Every arrow held (keys, or fingers on the pad) is in `held`; two at once
// combine, e.g. forward + left = "forward-left" (forward, curving left). The move is sent
// now and repeated until everything is released, then the robot gets "stop".
const held = new Set();
let driveTimer = null;
let driveMove = null;

function currentMove() {
  const v = held.has("forward") === held.has("back") ? "" : held.has("forward") ? "forward" : "back";
  const h = held.has("left") === held.has("right") ? "" : held.has("left") ? "left" : "right";
  return v && h ? `${v}-${h}` : v || h || null;
}

function updateDrive() {
  document.querySelectorAll("[data-drive]").forEach((b) => b.classList.toggle("held", held.has(b.dataset.drive)));
  const move = currentMove();
  if (move === driveMove) return;
  clearInterval(driveTimer);
  driveTimer = null;
  driveMove = move;
  if (move) {
    send("cmd", move);
    driveTimer = setInterval(() => send("cmd", move), DRIVE_REPEAT_MS);
  } else {
    send("cmd", "stop");
  }
}

function press(direction) {
  held.add(direction);
  updateDrive();
}
function release(direction) {
  held.delete(direction);
  updateDrive();
}
function stopDrive() {
  held.clear();
  if (driveMove) updateDrive();
}

document.querySelectorAll("[data-drive]").forEach((b) => {
  b.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    b.setPointerCapture(e.pointerId);
    press(b.dataset.drive);
  });
  b.addEventListener("pointerup", () => release(b.dataset.drive));
  b.addEventListener("pointercancel", () => release(b.dataset.drive));
  b.addEventListener("contextmenu", (e) => e.preventDefault());   // long press on phones
});

const KEYS = { ArrowUp: "forward", ArrowDown: "back", ArrowLeft: "left", ArrowRight: "right" };
document.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT") return;
  if (KEYS[e.key]) {
    e.preventDefault();
    if (!e.repeat) press(KEYS[e.key]);
  } else if (e.key === " ") {
    e.preventDefault();
    stopDrive();
    send("cmd", "stop");
  }
});
document.addEventListener("keyup", (e) => {
  if (KEYS[e.key]) release(KEYS[e.key]);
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
