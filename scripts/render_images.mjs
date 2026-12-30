// Capture HTML pages with Chrome's DevTools protocol. Called by scripts/images.py.
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const [browser, manifest] = process.argv.slice(2);
const jobs = JSON.parse(fs.readFileSync(manifest, "utf8"));
const profile = fs.mkdtempSync(path.join(path.dirname(manifest), "chrome-"));
const args = [
  "--headless=new",
  "--disable-gpu",
  "--hide-scrollbars",
  "--no-first-run",
  "--remote-debugging-port=0",
  "--user-data-dir=" + profile,
  "about:blank",
];
if (process.platform === "linux" && process.getuid?.() === 0) args.unshift("--no-sandbox");
const child = spawn(browser, args, { stdio: "ignore" });
const exited = new Promise((resolve) => child.once("exit", resolve));
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let ws;

try {
  const portFile = path.join(profile, "DevToolsActivePort");
  for (let i = 0; i < 100 && !fs.existsSync(portFile); i++) {
    if (child.exitCode !== null) throw new Error("Chrome exited before opening");
    await sleep(100);
  }
  if (!fs.existsSync(portFile)) throw new Error("Chrome did not start");
  const port = fs.readFileSync(portFile, "utf8").split("\n")[0];
  const targets = await (await fetch("http://127.0.0.1:" + port + "/json")).json();
  ws = new WebSocket(targets.find((t) => t.type === "page").webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.onopen = resolve;
    ws.onerror = reject;
  });
  let id = 0;
  const pending = new Map();
  ws.onmessage = ({ data }) => {
    const msg = JSON.parse(data);
    if (!pending.has(msg.id)) return;
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message));
    else resolve(msg.result);
  };
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const n = ++id;
      pending.set(n, { resolve, reject });
      ws.send(JSON.stringify({ id: n, method, params }));
    });

  for (const job of jobs) {
    await send("Emulation.setDeviceMetricsOverride", {
      width: job.width,
      height: job.height,
      deviceScaleFactor: 2,
      mobile: false,
    });
    await send("Page.navigate", { url: job.url });
    let ready = false;
    for (let i = 0; i < 100; i++) {
      const r = await send("Runtime.evaluate", {
        expression:
          "location.href === " + JSON.stringify(job.url) + ' && document.readyState === "complete"',
        returnByValue: true,
      });
      if (r.result.value) {
        ready = true;
        break;
      }
      await sleep(50);
    }
    if (!ready) throw new Error("Could not load " + job.url);
    await send("Runtime.evaluate", {
      expression:
        "document.fonts.ready.then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))))",
      awaitPromise: true,
    });
    const shot = await send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(job.png, Buffer.from(shot.data, "base64"));
  }
} finally {
  ws?.close();
  if (child.exitCode === null) child.kill();
  await Promise.race([exited, sleep(3000)]);
}
