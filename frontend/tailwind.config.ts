import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        agri: {
          50: "#f2f8f4",
          100: "#e0f0e5",
          200: "#c2e0cc",
          600: "#1f7a45",
          700: "#166534",
          800: "#14532d",
          900: "#0d3b20",
        },
      },
    },
  },
  plugins: [],
};

export default config;
