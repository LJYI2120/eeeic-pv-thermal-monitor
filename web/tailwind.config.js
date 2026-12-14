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
        slate: {
          50: "#17263a",
          100: "#203149",
          200: "#2e4058",
          300: "#43546a",
          400: "#65758a",
          500: "#8492a3",
          600: "#a8b5c3",
          700: "#ced9e4",
          800: "#e6eef6",
          900: "#f7faff",
          950: "#ffffff",
        },
        blue: {
          50: "#edf5ff",
          100: "#dceaff",
          200: "#bed8ff",
          300: "#1677ff",
          400: "#3a8dff",
          500: "#1677ff",
          600: "#0f63da",
          950: "#eef5ff",
        },
        emerald: {
          200: "#12633a",
          300: "#16834d",
          400: "#00B42A",
          500: "#00B42A",
          600: "#008c20",
          950: "#ebf8ef",
        },
        orange: {
          200: "#9b4b00",
          300: "#cf6500",
          400: "#FF7D00",
          500: "#FF7D00",
          950: "#fff4e8",
        },
        red: {
          200: "#9f151b",
          300: "#c81d24",
          400: "#F5222D",
          500: "#F5222D",
          600: "#cb151f",
          950: "#fff0f0",
        },
      },
      boxShadow: {
        panel: "0 16px 45px rgba(33,58,91,.09), 0 2px 8px rgba(33,58,91,.045)",
        soft: "0 8px 24px rgba(33,58,91,.08)",
      },
      gridTemplateColumns: {
        dashboard: "340px minmax(0, 1fr)",
      },
    },
  },
  plugins: [],
};
