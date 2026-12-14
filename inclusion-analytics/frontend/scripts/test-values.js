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

// Test new values:
console.log("Warning #9A4206 on #FFF0D5:", getContrast("#9A4206", "#FFF0D5").toFixed(2));
console.log("Warning #A14607 on #FFF0D5:", getContrast("#A14607", "#FFF0D5").toFixed(2));
console.log("Dark input border #5E85A8 on #12293F:", getContrast("#5E85A8", "#12293F").toFixed(2));
console.log("Dark input border #668EA9 on #12293F:", getContrast("#668EA9", "#12293F").toFixed(2));

