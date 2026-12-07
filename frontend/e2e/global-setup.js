import { spawn } from "node:child_process";
import { createServer } from "node:net";
import { setTimeout as delay } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { django, startApi } from "./django.js";

const frontend = fileURLToPath(new URL("../", import.meta.url));

async function checkPort(port) {
  const probe = createServer();
  await new Promise((resolve, reject) => {
    probe.once("error", reject);
    probe.listen(port, "127.0.0.1", resolve);
  });
  await new Promise((resolve) => probe.close(resolve));
}

function manage(child) {
  const server = { child, error: null };
  child.on("error", (error) => { server.error = error; });
  server.closed = new Promise((resolve) => child.once("close", resolve));
  return server;
}

async function ready(url, server) {
  const deadline = Date.now() + 120_000;
  while (Date.now() < deadline) {
    if (server.error) throw server.error;
    if (server.child.exitCode !== null || server.child.signalCode !== null) {
      throw new Error(`Test server exited before ${url} was ready.`);
    }
    const response = await fetch(url, { signal: AbortSignal.timeout(1_000) }).catch(() => null);
    await response?.body?.cancel();
    if (response?.ok) return;
    await delay(250);
  }
  throw new Error(`Timed out waiting for ${url}.`);
}

async function stop(server) {
  if (!server) return;
  server.child.kill();
  await server.closed;
}

export default async function setUpTestServers() {
  await Promise.all([checkPort(58000), checkPort(55173)]);
  django(["migrate", "--noinput"]);
  django(["seed_e2e", "--reset"]);
  const api = manage(startApi());
  let vite;
  try {
    vite = manage(spawn(process.execPath, ["node_modules/vite/bin/vite.js", "--host", "127.0.0.1",
                                         "--port", "55173", "--strictPort"], {
      cwd: frontend, windowsHide: true, stdio: "inherit",
      env: { ...process.env, VITE_API_BASE_URL: "http://127.0.0.1:58000/api/v1" },
    }));
    await Promise.all([ready("http://127.0.0.1:58000/api/health/", api), ready("http://127.0.0.1:55173/login", vite)]);
  } catch (error) {
    await Promise.all([stop(api), stop(vite)]);
    throw error;
  }

  return async () => {
    try {
      await Promise.all([stop(api), stop(vite)]);
    } finally {
      django(["seed_e2e", "--reset"]);
    }
  };
}
