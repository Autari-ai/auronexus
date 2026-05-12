import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#f5f4ef",
        ink: "#1a1a18",
        muted: "#5f5e5a",
        line: "rgba(0,0,0,0.12)",
        p1: { bg: "#E6F1FB", fg: "#0C447C", line: "#85B7EB" },
        p2: { bg: "#E1F5EE", fg: "#085041", line: "#5DCAA5" },
        p3: { bg: "#FAEEDA", fg: "#633806", line: "#EF9F27" },
        p4: { bg: "#EEEDFE", fg: "#3C3489", line: "#AFA9EC" },
        p5: { bg: "#FAECE7", fg: "#712B13", line: "#F0997B" },
        p6: { bg: "#FDE8F5", fg: "#7A1255", line: "#E87ACC" },
        hitl: { bg: "#FCEBEB", fg: "#791F1F", line: "#F09595" },
        hotl: { bg: "#FAEEDA", fg: "#633806", line: "#EF9F27" },
        hootl: { bg: "#EAF3DE", fg: "#27500A", line: "#97C459" },
      },
      fontFamily: { sans: ["system-ui", "-apple-system", "sans-serif"] },
    },
  },
} satisfies Config;
