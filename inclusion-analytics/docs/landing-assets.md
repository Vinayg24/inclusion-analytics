# Inclusion Analytics — Landing Page Asset Specification

This document provides explicit instructions for sourcing, optimizing, placing, and managing imagery on the public landing page hero and promotional sections.

---

## 1. Hero Cutout Image Specification

The hero visual features a bold, humanizing cutout image of an institutional leader or diverse team member layered dynamically across the giant poster headline.

### Asset Requirements
- **Directory**: `frontend/public/images/`
- **File Name**: `hero-person.webp` (or `hero-person.png`)
- **Dimensions**: Minimum **800px × 1000px** (ideal aspect ratio ~4:5 or 3:4).
- **Format**: Transparent **WebP** (recommended) or 32-bit PNG with alpha channel.
- **File Size**: Target **< 150 KB** after compression.

---

## 2. Background Removal & Preparation Workflow

1. **Select Licensed Photography**:
   - Choose a photo with strong edge contrast, natural warm institutional lighting, and authentic expression (professional, thoughtful, warm).
   - Ensure you hold the commercial / institutional license for the photo.
2. **Remove Background**:
   - Use high-precision alpha matting (e.g. Photoshop Select Subject / Refine Hair, or AI tools like `rembg` / clipping magic).
   - Ensure fine details around hair, shoulders, and eyeglasses do not have white or gray halos.
3. **Tint / Edge Calibration**:
   - Subtle rim lighting matching Deep Blue (`#07518A`) helps the cutout blend seamlessly into the deep-blue hero canvas.
4. **Export & Optimize**:
   ```bash
   cwebp -q 85 -alpha_q 100 input.png -o hero-person.webp
   ```
5. **Drop into Directory**:
   Place the resulting file at:
   `frontend/public/images/hero-person.webp`

---

## 3. Fallback Motif (Zero-Asset Guarantee)

When no external image file is present (or in air-gapped deployments), the hero automatically renders an intentional geometric data-visual motif:
- A prominent electric-yellow circle accent (`#F5E500`, 3:1+ against deep blue).
- A series of SVG concentric equity benchmark curves and demographic nodes.
- **Design Invariant**: The layout NEVER looks like a missing image placeholder or empty broken frame. It stands as an intentional, high-impact editorial poster graphic.

---

## 4. `next/image` Implementation Checklist

- [x] Use `next/image` for automatic optimization and modern format serving (AVIF/WebP).
- [x] Mark with `priority` attribute because this cutout is the Largest Contentful Paint (LCP) element on desktop.
- [x] Provide explicit `width` and `height` properties to prevent Cumulative Layout Shift (CLS < 0.05).
- [x] Set descriptive `alt` text (e.g., `"Institutional diversity officer reviewing equity data"`) or `alt=""` if strictly decorative behind/over headline.
- [x] On mobile viewports (< 1024px), stack the image cleanly below the headline to prevent overlapping illegibility.

