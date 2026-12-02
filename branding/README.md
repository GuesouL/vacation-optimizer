# BridgeDay brand files

Logo by gueso (`original-mockup.jpg`, the design sheet). The SVGs are **traced** from it, not
redrawn, so the shapes are the designer's own:

1. `trace.py` crops the symbol, scales it up 6x, snaps every pixel to the three brand colors,
   and traces each color with vtracer into smooth curves.
   `python3 trace.py original-mockup.jpg 325,305,855,570 sym-traced.svg 1.1`
2. `compose.py` places the traced symbol with the wordmark ("BridgeDay" in Figtree Bold,
   converted to outlines by `text2path.py`, so it doesn't need the font installed) and writes
   the full logo, horizontal logo, symbol, app icons and favicon. Needs `figtree.woff2` here
   (Google Fonts, OFL) and `pip install fonttools brotli vtracer`.

| Color | Hex | Used for |
| --- | --- | --- |
| Teal | `#1B4F5F` | calendar, "Bridge" |
| Brown | `#8B5E3C` | bridge, "Day" |
| Orange | `#E88638` | the bridge days |

Where the files live in the app:

- `frontend/public/brand/`: logos for pages, PWA icons (192, 512, maskable 512)
- `frontend/src/app/`: `favicon.ico`, `icon.svg`, `apple-icon.png` (180), `opengraph-image.png`
  (the link preview). Next.js turns these into the right `<link>`/`<meta>` tags by file name.
- `ios-icon-1024.png`: the App Store icon for the iPhone app (square, no transparency;
  iOS rounds the corners itself).
