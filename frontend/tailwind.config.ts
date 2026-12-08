import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        parchment: "#E8D3AA",
        ivory: "#F4E8CE",
        walnut: "#392419",
        ink: "#211811",
        gold: "#B28A45",
        bronze: "#80603A",
        terracotta: "#A65F43",
        forest: "#45513A",
        burgundy: "#713C37",
        stone: "#898071",
      },
      fontFamily: {
        display: ["var(--font-cormorant)", "Georgia", "serif"],
        heading: ["var(--font-cinzel)", "Georgia", "serif"],
        body: ["var(--font-lora)", "Georgia", "serif"],
        sans: ["var(--font-source-sans)", "system-ui", "sans-serif"],
        annotation: ["var(--font-im-fell)", "Georgia", "serif"],
      },
      boxShadow: {
        parchment: "0 10px 30px -12px rgba(33, 24, 17, 0.25), inset 0 0 28px rgba(178, 138, 69, 0.14)",
        ledger: "0 18px 40px -16px rgba(33, 24, 17, 0.35), 0 0 0 1px rgba(128, 96, 58, 0.35)",
        seal: "0 4px 12px rgba(113, 60, 55, 0.4), inset 0 1px 2px rgba(244, 232, 206, 0.3)",
      },
    },
  },
  plugins: [],
};

export default config;
