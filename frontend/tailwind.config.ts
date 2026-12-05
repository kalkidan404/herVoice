import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          burgundy: "var(--brand-burgundy)",
          peach: "var(--brand-peach)",
          terracotta: "var(--brand-terracotta)",
          espresso: "var(--brand-dark-espresso)",
          rose: "var(--brand-dark-rose)",
        },
        sv: {
          bg: "var(--sv-bg)",
          surface: "var(--sv-surface)",
          ink: "var(--sv-ink)",
          muted: "var(--sv-ink-muted)",
          border: "var(--sv-border)",
          primary: "var(--sv-primary)",
          accent: "var(--sv-accent)",
        },
      },
    },
  },
  plugins: [],
};

export default config;
