/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Figtree", "system-ui", "-apple-system", "sans-serif"],
        display: ["Fraunces", "Georgia", "serif"],
        hand: ["Caveat", "cursive"],
      },
      colors: {
        paper: "#FAF6EF",
        "paper-dark": "#1C1814",
        surface: "#FFFDF9",
        "surface-dark": "#26211C",
        ink: "#1F1B16",
        "ink-dark": "#F5EFE4",
        terracotta: {
          DEFAULT: "#B4472A",
          hover: "#9A3B22",
          soft: "#F7E6DF",
        },
        mustard: {
          DEFAULT: "#C98A12",
          soft: "#FBF1D7",
        },
        forest: {
          DEFAULT: "#3F6B4F",
          soft: "#E4EFE7",
        },
        kraft: {
          DEFAULT: "#E7D9C3",
          dark: "#352E26",
          line: "#D4C2A6",
        },
        // Keep semantic aliases mapped to the warm palette so nothing looks neon/indigo
        action: {
          DEFAULT: "#B4472A",
          hover: "#9A3B22",
          soft: "#F7E6DF",
        },
        intel: {
          DEFAULT: "#3F6B4F",
          light: "#558B68",
          soft: "#E4EFE7",
        },
        lost: {
          DEFAULT: "#C98A12",
          soft: "#FBF1D7",
        },
        found: {
          DEFAULT: "#3F6B4F",
          soft: "#E4EFE7",
        },
      },
      borderRadius: {
        ctrl: "6px",
        card: "8px",
      },
    },
  },
  plugins: [],
};
