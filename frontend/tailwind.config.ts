import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0a0a0e",
        "bg-1": "#101015",
        "bg-2": "#16161d",
        "bg-3": "#1d1d26",
        "text-1": "#f4f4f5",
        "text-2": "#c5c5cd",
        "text-3": "#88888f",
        "text-4": "#55555c",
        stroke: "#26262f",
        "stroke-soft": "#1c1c24",
        cyan: "#00e0c4",
        emerald: "#34d399",
        rose: "#fb7185",
        amber: "#fbbf24",
        violet: "#a78bfa",
      },
      fontFamily: {
        display: ["Archivo", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
