Semiotic-Inspired Icon Set (Original SVGs)
=========================================
This is an original, Semiotic-Standard-inspired pictogram set for your UI projects.
- Style: single-color (uses currentColor), solid silhouettes, geometric forms.
- Drawn by scripts/draw_packs.py (December 2026 redraw); do not edit the SVGs by hand.
- Files: 18 SVGs under /semiotic_icons
- License: CC BY 4.0 (credit: John M. Knight + ChatGPT assist).

USAGE (Web/CSS)
---------------
1. Place SVGs in your web root (e.g., /local/icons/semiotic/ in Home Assistant).
2. Use as masks so you can tint via CSS:
   .semiotic { width: 28px; height: 28px; display:inline-block; background-color:#1b1b1f; }
   .semiotic.airlock { -webkit-mask:url('/local/icons/semiotic/airlock.svg') no-repeat center/contain; mask: url('/local/icons/semiotic/airlock.svg') no-repeat center/contain; }

HOME ASSISTANT
--------------
Option A (button-card):
- type: custom:button-card
  name: Airlock
  styles:
    card: [border: '1.5px solid var(--moon-border)', border-radius: '14px', padding: '10px']
    icon: [width: 28px, height: 28px, color: var(--primary-text-color)]
  icon: /local/icons/semiotic/airlock.svg

Option B (picture entity):
- type: picture-entity
  entity: binary_sensor.airlock
  image: /local/icons/semiotic/airlock.svg

Coloring tips:
- Because SVGs use currentColor, you can color them via CSS filters or inline style (for picture-entity use a tinted PNG or wrap in HTML card).
