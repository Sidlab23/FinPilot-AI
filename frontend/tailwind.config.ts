import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50:  "#f0fdf4",
          100: "#dcfce7",
          200: "#bbf7d0",
          300: "#86efac",
          400: "#4ade80",
          500: "#22c55e",
          600: "#16a34a",
          700: "#15803d",
          800: "#166534",
          900: "#14532d",
        },
        gold: {
          300: "#fcd34d",
          400: "#fbbf24",
          500: "#f59e0b",
        },
      },
      keyframes: {
        floatUp: {
          "0%":   { transform: "translateY(0) rotate(0deg)",   opacity: "0.8" },
          "100%": { transform: "translateY(-120px) rotate(20deg)", opacity: "0" },
        },
        coinSpin: {
          "0%":   { transform: "rotateY(0deg)" },
          "100%": { transform: "rotateY(360deg)" },
        },
        pulse2: {
          "0%, 100%": { opacity: "1" },
          "50%":      { opacity: "0.5" },
        },
        slideIn: {
          "0%":   { transform: "translateY(16px)", opacity: "0" },
          "100%": { transform: "translateY(0)",    opacity: "1" },
        },
        shimmer: {
          "0%":   { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition:  "200% 0" },
        },
      },
      animation: {
        "float-up":   "floatUp 3s ease-in infinite",
        "coin-spin":  "coinSpin 2s linear infinite",
        "pulse2":     "pulse2 2s ease-in-out infinite",
        "slide-in":   "slideIn 0.4s ease-out",
        "shimmer":    "shimmer 2s linear infinite",
      },
    },
  },
  plugins: [],
};

export default config;
