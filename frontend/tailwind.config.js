/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#060d1b",
          900: "#0b1528",
          800: "#111f38",
          700: "#1b2e4d",
          600: "#284066",
        },
        accent: {
          400: "#2dd4bf",
          500: "#14b8a6",
          600: "#0d9488",
        },
      },
      keyframes: {
        scanLine: {
          "0%": { transform: "translateY(0%)", opacity: "0.2" },
          "50%": { transform: "translateY(100%)", opacity: "1" },
          "100%": { transform: "translateY(0%)", opacity: "0.2" },
        },
      },
      animation: {
        "scan-line": "scanLine 2s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
