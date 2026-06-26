/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0b1020",
        panel: "#121a2b",
        line: "#263149",
        mint: "#42d6a4",
        amber: "#f7b955",
        coral: "#ff6b6b",
        sky: "#63b3ff"
      }
    }
  },
  plugins: []
};

