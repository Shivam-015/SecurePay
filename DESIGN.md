# SecurePay design system: Serene Blue, Bridge hero

Locked system for every SecurePay page. Hand-written, no generator or hook involved. Change it on purpose, not by accident. Previous versions are backed up in `.backup-pre-bridge/` (the Serene Blue build) and `.backup-pre-serene/` (Refract).

SecurePay is a college freelance-marketplace demo. People agree work as milestone contracts, record simulated payments, and keep a tamper-evident ledger of what happened. The interface reads like a well-kept ledger book: calm, spacious, exact. Space Cadet ink carries the page, 1px hairlines carry the structure, and colour is used for meaning only.

## Idea

The product connects two parties across a gap and keeps the record of the crossing. The home hero says that with one picture: a stone arch bridge between two dusky cliffs, two small figures on the span, mist in layers beneath. It is an illustration drawn in the locked palette (inline SVG, no photograph, no generated image), so it is crisp at any size and weighs a few KB. Everything below the hero is a plain, ruled, editorial page.

Taken from the reference image: one full-bleed atmospheric hero, a centred headline, a pill-shaped centred top bar. Not taken: its copy, floating glass cards over scenery, glow blobs, gradient orbs, glassmorphism, or the video-card widget.

## Colour tokens (locked)

Declared once, in `static/css/tokens.css` (`:root` and the dark block). No literal colour anywhere else.

```css
:root {
  /* locked colours */
  --space-cadet:   #25344F;  /* dark anchor, ink on light surfaces, primary controls */
  --slate-gray:    #617891;  /* hairlines, control borders, icons, structural accents */
  --tan:           #D5B893;  /* warm highlight surface, tags, accents */
  --coffee:        #6F4D38;  /* hover states, editorial touches */
  --caput-mortuum: #632024;  /* ONLY errors, disputes, warnings, destructive actions */
  --canvas:        #F4F6F8;  /* light mist ground */
  --canvas-2:      #EBEFF3;  /* bands, wells, table heads */
  --surface:       #FFFFFF;  /* inputs, paper, invoice */

  /* derived roles */
  --color-ink:      var(--space-cadet);
  --color-muted:    #50657F;   /* small muted text: slate pulled toward ink, 5.5:1 on canvas */
  --color-rule:     color-mix(in oklab, var(--slate-gray) 30%, var(--canvas));
  --color-line:     var(--slate-gray);          /* control edges, icons: 4.2:1, never small text */
  --color-hover:    var(--coffee);
  --color-alert:    var(--caput-mortuum);
  --color-alert-soft: color-mix(in oklab, var(--caput-mortuum) 9%, var(--canvas));
  --color-warm-soft:  color-mix(in oklab, var(--tan) 32%, var(--canvas));
}
```

**Dark theme** (toggle kept, both ship): canvas `#1A2438`, bands `#202C44`, surface `#25344F`, ink `#F4F6F8`, muted `#A9B6C4`, accent and primary button Tan with Space Cadet text, hover `#E8D6BB`, alert tint `#E3A0A4` on `#3A2430` (the base Caput Mortuum is only 1.7:1 on navy, so a readable tint replaces it on dark surfaces).

Contrast, computed from the WCAG formula (not tool-verified):

| Pair | Ratio |
| --- | --- |
| Space Cadet on canvas / on white | 11.5 / 12.5 |
| Muted `#50657F` on canvas / on canvas-2 | 5.5 / 5.2 |
| Slate Gray on canvas | 4.2 (borders, icons, 18px+ only) |
| Space Cadet on Tan | 6.6 |
| Coffee on canvas / on white | 6.9 / 7.5 |
| Coffee on Tan | 4.0, so Coffee text is never placed on Tan; ink goes on Tan |
| Caput Mortuum on canvas | 11 |
| White on Space Cadet | 12.5 |
| Dark theme: ink on canvas / muted / Tan accent / alert tint | 14.3 / 7.5 / 8.2 / 7.3 |

Rules:
- Space Cadet is the dominant ink: headings, body, nav, primary buttons.
- Slate Gray draws lines, borders and icons. It never carries small text.
- Tan is a surface and an accent, never text colour on light. Coffee is for hover and small editorial touches, never on Tan.
- Caput Mortuum appears only on errors, disputes, warnings and destructive controls.

## Hero (home page only)

One cohesive full-bleed section, not a split box.

- **Stage:** an inline SVG scene spanning the full viewport width, about 78vh (min 34rem, max 52rem). Sky is a vertical blend from Space Cadet at the top to a mist tint near the horizon; two cliffs in layered Space Cadet and Slate tones frame left and right; a stone arch spans between them; two small figure silhouettes stand on the arch; three soft mist bands (flat opacity shapes, no blur filter) run under the span. All fills are the locked palette and derived mixes.
- **Scrim:** a vertical gradient overlay from `#25344F` at about 72% opacity behind the text area, fading out toward the bridge, so the headline and buttons sit on a dark, even ground. Headline over the scrim is `--canvas` on Space Cadet, 11:1 or better at every point text can sit.
- **Content, centred:** one headline ("Agree the work. Deliver in steps. Keep the record."), one sentence, two buttons (Tan primary "Browse services", outlined "Create an account"). Nothing else. No badge, no stat row, no floating card.
- **Nav:** a centred pill bar, 1px hairline border, solid Space Cadet at 92% fill (solid, no blur), wordmark left, links and one Tan action inside the pill, theme toggle beside it. On inner pages the same pill sits on the canvas as a plain Space Cadet bar. Below 72rem it collapses to a Menu button with a full-width panel.
- **Motion:** the headline and buttons fade up 8px over 400ms once; the mist bands drift 6px sideways over 24s on `transform` only. Both stop under `prefers-reduced-motion`.
- **Fold:** headline, sentence and both buttons are visible at 1280 x 800 without scrolling.
- **Photo slot:** the SVG can be replaced by a real photograph later by swapping one element; the scrim stays.

## Typography

- **Display:** Newsreader (serif), weight 400, tracking -0.012em, sentence case, one colour. **Body and UI:** Hanken Grotesk 400/500/600/700, 16px, line height 1.6. Both load from Google Fonts with `display=swap` and system serif and sans stacks as fallbacks.
- **Figures:** every currency amount, escrow value, invoice number, contract ID, date and count uses `font-variant-numeric: tabular-nums lining-nums`.
- **Code and hashes:** the system monospace stack, only for fingerprints and event hashes.
- Labels, table heads, tags, nav links: Hanken Grotesk 500, a step smaller, sentence case, untracked. No capital-letter labels, no eyebrows.

| Token | Size | Use |
| --- | --- | --- |
| `--text-xs` | 13px | captions, meta, table heads |
| `--text-sm` | 15px | secondary text, nav |
| `--text-md` | 16px | body |
| `--text-lg` | 19px | lead text |
| `--text-xl` | 24px | h3, card titles |
| `--text-2xl` | 32px | h2 |
| `--text-3xl` | 44px | page h1 |
| `--text-display` | clamp(3rem, 2rem + 4.5vw, 5.5rem) | hero headline only |
| `--figure` | clamp(2rem, 1.4rem + 2vw, 3rem) | totals and stat figures |

## Spacing and layout

- 4px base: 4, 8, 12, 16, 24, 32, 48, 64, 96, 128. Container 1160px centred; gutters 64 / 24 / 16 by breakpoint; at 1920 the gutters grow, the measure does not.
- **Below the hero:** crisp editorial sections divided by 1px hairlines: the ledger example beside its explanation, a two-column "If you hire / If you offer services" ruled list, a quiet closing band on `--canvas-2`.
- **Lists as tables:** contracts, invoices, disputes, activity and messages are ruled rows with sentence-case column heads, amounts right-aligned in tabular figures, hover tinted `--color-warm-soft`. On phones each row stacks.
- **Contract page:** a document column (parties, scope, numbered milestones on a 1px rail with square nodes, ledger timeline) and a sticky summary column (status, total in the figure style, one next action).
- **Invoice:** a white paper sheet with a hairline border, parties in columns, ruled line items, total in the figure style.
- **Forms:** one column, labels above, 1px slate borders, fieldsets separated by hairlines.
- Breakpoints: 72rem nav collapse, 64rem stack two-column layouts, 40rem phone.

## Components

- **Surfaces:** flat. A panel is `--surface` with a 1px `--color-rule` border and a 6px radius. No drop shadows; the one exception is the open mobile menu panel (`0 8px 24px` at 12% ink).
- **Radius:** 6px controls and panels, 2px tags. The nav pill is the only fully rounded element.
- **Primary button:** Space Cadet fill, white text, 48px; hover Coffee; active moves 1px; disabled 55%. On dark surfaces (hero, top bar, footer) the primary is Tan with Space Cadet text.
- **Secondary:** transparent, 1px Slate border, ink text; hover fills `--color-warm-soft`, border Coffee. **Destructive:** transparent, 1px Caput Mortuum border and text.
- **Status tags** (label always names the state): proposed / awaiting funding / open: Tan fill, ink text. Accepted / in progress / funded / submitted: `--canvas-2` fill, slate border. Completed / released / resolved: Space Cadet fill, white text. Rejected / withdrawn: outlined, muted. Dispute / under review / high risk: Caput Mortuum text on `--color-alert-soft` with a Caput border.
- **Flash messages:** hairline panel, 3px left bar in the level colour (ink, Coffee, Caput Mortuum), text in ink.
- **Focus:** 2px Space Cadet outline, 2px offset (Tan on dark anchors), instantly. **Empty states:** one sentence, one action.

## Motion

Hover and focus transitions 120 to 200ms on colour, background and border only. One load fade-up on the hero and page titles (`transform` and `opacity`), content visible with scripting off. One slow mist drift in the hero. Nothing else moves. `prefers-reduced-motion: reduce` removes all of it. No parallax, no blobs, no looping glow.

## Voice

Plain, specific, a little formal, like a record. No em dashes, no arrows on links, no slogans, no invented figures. Payments are simulated and the interface says so. Verification copy states its limit: hash chaining shows whether stored history was edited; it is not a digital signature or an independent timestamp.

## Accessibility

AA contrast in both themes (table above); skip link first; one `h1` per page; landmarks; `:focus-visible` on everything interactive; keyboard path for the mobile menu with Escape; status never by colour alone; 44px touch targets; the hero SVG is `aria-hidden` and decorative.

## Do-nots

- No Caput Mortuum outside errors, disputes, warnings and destructive actions.
- No Tan or Coffee body text, no Coffee on Tan.
- No gradients except the single hero sky and scrim; no backdrop blur, glass, glow, orbs or blobs; no drop shadows beyond the mobile menu.
- No colour or font outside the token blocks. No card inside a card.
- No change to routes, forms, views or backend logic.

## Plan and file list (awaiting approval)

Only these are edited, after approval. Backups are already in `.backup-pre-bridge/` (DESIGN.md, `static/css`, `static/js`).

1. `static/css/tokens.css`: add the hero tokens (sky stops, scrim, pill), the `--color-muted` tweak and the display clamp; dark tokens unchanged.
2. `static/css/site.css`: new `.hero` (full-bleed stage, scrim, centred content), pill nav (home) and plain bar (inner pages), mist drift keyframes; the rest of the system stays, with table-style list polish for contracts, invoices, disputes and activity.
3. `static/js/site.js`: nav toggle and theme toggle stay; add a `scrolled` class on the nav only if needed; no canvas.
4. Templates: `accounts/templates/accounts/base.html` (pill nav markup, hero block position), `accounts/templates/accounts/home.html` (SVG bridge scene and scrim), and class-level touches in `contracts`, `invoices`, `disputes`, `notifications`, `messaging` list templates for the table rows. Routes, forms, `{% url %}` tags and field names untouched; I will re-compare the counts (99 links, 26 forms, 25 csrf tokens, 34 buttons, 1 input) afterwards.
5. Verification: `manage.py check`, `makemigrations --check`, `manage.py test`, contrast spot checks in light and dark, and browser checks at 1280 and 390 wide, including the open mobile menu.
