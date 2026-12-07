/** @type {import('tailwindcss').Config} */
// Palette and design tokens follow SRS §4.10 (modern SaaS dashboard look).
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: "#3156b8",
          50: "#f0f4ff",
          100: "#dfe8ff",
          600: "#3156b8",
          700: "#264596",
          800: "#182d62",
        },
        gold: {
          DEFAULT: "#e7bc65",
          600: "#c89736",
        },
        status: {
          healthy: "#10b981", // emerald — healthy projects
          atrisk: "#f59e0b", // amber — at risk
          blocked: "#f43f5e", // rose — blocked
        },
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "sans-serif"],
      },
      borderRadius: {
        card: "16px",
      },
      boxShadow: {
        card: "0 2px 4px -2px rgba(21,35,60,0.04), 0 6px 20px -12px rgba(21,35,60,0.08)",
      },
      transitionTimingFunction: {
        "ease-in-out": "cubic-bezier(0.4, 0, 0.2, 1)",
      },
    },
  },
  plugins: [],
};
