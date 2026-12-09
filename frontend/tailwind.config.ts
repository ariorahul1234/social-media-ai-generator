import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Dark navy surfaces
        ink: {
          950: "#0b0a14",
          900: "#12101f",
          850: "#171528",
          800: "#1d1a32",
          700: "#2a2643",
          600: "#3a3559",
        },
        // Violet brand
        brand: {
          50: "#f5f3ff",
          100: "#ede9fe",
          300: "#c4b5fd",
          400: "#a78bfa",
          500: "#8b5cf6",
          600: "#7c3aed",
          700: "#6d28d9",
          800: "#5b21b6",
          900: "#4c1d95",
        },
      },
      fontFamily: {
        sans: ["Inter", "Segoe UI", "system-ui", "-apple-system", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(139,92,246,0.35), 0 10px 30px -10px rgba(124,58,237,0.6)",
      },
    },
  },
  plugins: [],
};

export default config;
