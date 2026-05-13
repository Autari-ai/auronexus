import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // ─── Autari brand core (per Autari_Brand_Identity_v2) ───
        bark: "#1A1208",        // primary dark — nav, body text
        ember: "#C84B0F",       // primary accent — CTAs, highlights
        terracotta: "#E8A87C",  // secondary accent — badges, warm highlights
        cream: "#F7F4EF",       // primary light bg
        linen: "#EDE8E0",       // secondary light surface — cards on cream, input bg

        // ─── Semantic aliases used across the app ───
        canvas: "#F7F4EF",                 // = cream
        ink: "#1A1208",                    // = bark
        muted: "#6B5D4F",                  // warm grey, brand-tone
        line: "rgba(26,18,8,0.12)",        // bark @ 12% — borders/dividers

        // ─── Phase pills (functional categorization, kept) ───
        p1: { bg: "#E6F1FB", fg: "#0C447C", line: "#85B7EB" },
        p2: { bg: "#E1F5EE", fg: "#085041", line: "#5DCAA5" },
        p3: { bg: "#FAEEDA", fg: "#633806", line: "#EF9F27" },
        p4: { bg: "#EEEDFE", fg: "#3C3489", line: "#AFA9EC" },
        p5: { bg: "#FAECE7", fg: "#712B13", line: "#F0997B" },
        p6: { bg: "#FDE8F5", fg: "#7A1255", line: "#E87ACC" },

        // ─── Oversight modes (functional, kept) ───
        hitl:  { bg: "#FCEBEB", fg: "#791F1F", line: "#F09595" },
        hotl:  { bg: "#FAEEDA", fg: "#633806", line: "#EF9F27" },
        hootl: { bg: "#EAF3DE", fg: "#27500A", line: "#97C459" },
      },
      fontFamily: {
        sans: ['"DM Sans"', "system-ui", "-apple-system", "sans-serif"],
      },
      letterSpacing: {
        display: "-0.04em",   // hero
        heading: "-0.03em",   // section
      },
    },
  },
} satisfies Config;
