import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.jsx"],
    maxWorkers: 1,
    coverage: {
      provider: "v8",
      include: ["src/pages/{ProjectDetail,Materials,Expenses}.jsx"],
      reporter: ["text", "html", "cobertura"],
    },
  },
});
