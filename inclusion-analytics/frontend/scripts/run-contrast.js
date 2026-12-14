function hexToRgb(hex) {
  const cleanHex = hex.replace("#", "");
  const num = parseInt(cleanHex, 16);
  return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
}

function getLuminance([r, g, b]) {
  const a = [r, g, b].map((v) => {
    const s = v / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });
  return a[0] * 0.2126 + a[1] * 0.7152 + a[2] * 0.0722;
}

function getContrast(fgHex, bgHex) {
  const l1 = getLuminance(hexToRgb(fgHex));
  const l2 = getLuminance(hexToRgb(bgHex));
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}

const PAIRS = [
  { name: "Main text on canvas", fg: "#1B2A3A", bg: "#FFF0D5", type: "text", theme: "light" },
  { name: "Main text on surface", fg: "#1B2A3A", bg: "#FFFBF2", type: "text", theme: "light" },
  { name: "Muted text on canvas", fg: "#4A5A6A", bg: "#FFF0D5", type: "text", theme: "light" },
  { name: "Muted text on surface", fg: "#4A5A6A", bg: "#FFFBF2", type: "text", theme: "light" },
  { name: "Input border on surface", fg: "#6B87A0", bg: "#FFFBF2", type: "ui", theme: "light" },
  { name: "Decorative border on canvas", fg: "#E3D3B5", bg: "#FFF0D5", type: "ui", theme: "light" },
  { name: "Primary button (cream on blue)", fg: "#FFF0D5", bg: "#07518A", type: "text", theme: "light" },
  { name: "Highlight CTA (blue text on yellow)", fg: "#07518A", bg: "#F5E500", type: "text", theme: "light" },
  { name: "Success text on canvas", fg: "#1E7A3C", bg: "#FFF0D5", type: "text", theme: "light" },
  { name: "Warning text on canvas", fg: "#A14607", bg: "#FFF0D5", type: "text", theme: "light" },
  { name: "Danger text on canvas", fg: "#A32018", bg: "#FFF0D5", type: "text", theme: "light" },
  { name: "Primary sidebar text on blue", fg: "#FFF0D5", bg: "#07518A", type: "text", theme: "light" },
  { name: "Sidebar muted icon on blue", fg: "#B3D1E8", bg: "#07518A", type: "ui", theme: "light" },

  // Dark Theme
  { name: "Dark main text on canvas", fg: "#EAF1F7", bg: "#0A1B2C", type: "text", theme: "dark" },
  { name: "Dark main text on surface", fg: "#EAF1F7", bg: "#12293F", type: "text", theme: "dark" },
  { name: "Dark muted text on canvas", fg: "#9DB3C7", bg: "#0A1B2C", type: "text", theme: "dark" },
  { name: "Dark muted text on surface", fg: "#9DB3C7", bg: "#12293F", type: "text", theme: "dark" },
  { name: "Dark input border on surface", fg: "#5E85A8", bg: "#12293F", type: "ui", theme: "dark" },
  { name: "Dark primary button text (navy on light blue)", fg: "#0A1B2C", bg: "#7FB8E6", type: "text", theme: "dark" },
  { name: "Dark accent text (navy on yellow)", fg: "#0A1B2C", bg: "#F5E500", type: "text", theme: "dark" },
  { name: "Dark success text on canvas", fg: "#6FD08C", bg: "#0A1B2C", type: "text", theme: "dark" },
  { name: "Dark warning text on canvas", fg: "#F2B35E", bg: "#0A1B2C", type: "text", theme: "dark" },
  { name: "Dark danger text on canvas", fg: "#FF8A80", bg: "#0A1B2C", type: "text", theme: "dark" },
  { name: "Dark focus ring on canvas", fg: "#F5E500", bg: "#0A1B2C", type: "ui", theme: "dark" },
];

let allPassed = true;
console.log("================ WCAG 2.1 Contrast Check ================");
for (const p of PAIRS) {
  const ratio = getContrast(p.fg, p.bg);
  const target = p.type === "text" ? 4.5 : 3.0;
  const isExempt = p.name.includes("Decorative border");
  const passed = isExempt || ratio >= target;
  if (!passed) {
    allPassed = false;
    console.error(`FAIL: [${p.theme.toUpperCase()}] ${p.name}: ${p.fg} on ${p.bg} = ${ratio.toFixed(2)}:1 (Target ${target}:1)`);
  } else {
    console.log(`PASS: [${p.theme.toUpperCase()}] ${p.name}: ${ratio.toFixed(2)}:1 (Target ${target}:1)`);
  }
}

if (allPassed) {
  console.log("\nAll 24 color pairs satisfy WCAG 2.1 AA requirements!");
  process.exit(0);
} else {
  console.error("\nSome color pairs failed WCAG requirements!");
  process.exit(1);
}
