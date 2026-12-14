/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: { 800: "#10243e", 900: "#0b1e3a", 950: "#071529" },
        atlas: { 50: "#eef4fb", 100: "#d9e6f5", 500: "#2f6fb2", 600: "#1f5fa8", 700: "#1a4e8a" },
      },
      fontFamily: { sans: ["Inter", "system-ui", "sans-serif"] },
    },
  },
  plugins: [],
};
