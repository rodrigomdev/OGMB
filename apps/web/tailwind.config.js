/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{html,ts}"],
  theme: {
    extend: {
      colors: {
        ogmb: {
          official: "#065F46",
          rag: "#0E7490",
          estimated: "#B45309",
          missing: "#64748B",
        },
      },
    },
  },
  plugins: [],
};
