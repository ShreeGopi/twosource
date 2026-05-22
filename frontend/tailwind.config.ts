import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#151515",
        paper: "#fbfaf7",
        line: "#ded9cf",
        moss: "#526447",
        rust: "#a14f33",
        steel: "#40576a"
      }
    }
  },
  plugins: []
};

export default config;
