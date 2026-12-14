/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        normal: "#00B42A",
        warning: "#FF7D00",
        fault: "#F5222D",
        accent: "#1677FF",
      },
      boxShadow: {
        panel: "0 18px 55px rgba(0,0,0,.26), inset 0 1px 0 rgba(255,255,255,.035)",
        soft: "0 8px 30px rgba(0,0,0,.16)",
      },
      gridTemplateColumns: {
        dashboard: "340px minmax(0, 1fr)",
      },
    },
  },
  plugins: [],
};
