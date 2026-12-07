import { spawn, spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const backend = fileURLToPath(new URL("../../backend/", import.meta.url));

function command(args) {
  const database = process.env.WCPMS_E2E_DATABASE_URL;
  if (!database || new URL(database).pathname !== "/wcpms_e2e") {
    throw new Error("Set WCPMS_E2E_DATABASE_URL to the dedicated local wcpms_e2e database.");
  }
  return [
    process.env.WCPMS_PYTHON || "python",
    ["manage.py", ...args, "--settings=config.settings.test"],
    { cwd: backend, env: { ...process.env, TEST_DATABASE_URL: database, PYTHONUNBUFFERED: "1" },
      windowsHide: true, stdio: "inherit" },
  ];
}

export function startApi() {
  return spawn(...command(["runserver", "127.0.0.1:58000", "--noreload"]));
}

export function django(args, { capture = false } = {}) {
  const [python, argv, options] = command(args);
  const result = spawnSync(python, argv, {
    ...options, encoding: "utf8",
    stdio: capture ? ["ignore", "pipe", "inherit"] : options.stdio,
  });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`Django ${args[0]} exited with ${result.status}.`);
  return result.stdout;
}
