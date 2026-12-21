# SecurePay design system

Locked system for every SecurePay page. Theme: Terrazzo (Hallmark), applied at app-screen scope. Change it on purpose, not by accident. The previous direction is backed up in `.backup-pre-terrazzo/`.

## Identity

A specification sheet for agreed work: off-white paper, near-black ink, white plates ruled in 2px ink, and one rust signal. Pages read like a contract file: ruled rows, ruled sections, hashes in mono. Nothing is rounded, nothing glows, nothing is decorated.

Dials: ENERGY 2 / RHYTHM 2 / MOTION 1.

Signature: the contract ledger timeline on the contract page (ruled rows, event label, actor, hash in mono).

## Colour

All colours are tokens in `static/css/tokens.css` (light) and the `:root[data-theme="dark"]` block in `static/css/site.css` (dark). No literal colour is written past those blocks.

| Token | Light | Use |
| --- | --- | --- |
| `--color-paper` | warm off-white | page |
| `--color-paper-2`, `--color-paper-3` | deeper paper | footer, card offset |
| `--color-plate` | near white | cards, inputs, panels |
| `--color-ink`, `--color-ink-2` | near black | text, rules, primary buttons |
| `--color-muted` | grey-brown | secondary text (4.5:1 or better) |
| `--color-rule` | light rule | hairlines between rows |
| `--color-accent` | rust | hover, selected, hashes, step numbers, focus |
| `--color-warn`, `--color-error`, `--color-success` | status | chips and alerts, always with text |

Rust is the only signal. Controls are ink. Status chips pair a tint with a text label, never colour alone.

## Type

- Display: Syne 700, tight tracking, sentence case. Headings stay short because the face is wide.
- Body: Onest 400, 500, 700. Minimum 16px for reading text, 13px for labels.
- Mono: JetBrains Mono 500 for hashes, step numbers and codes only.
- Labels, table heads and nav links use the body face, one step smaller, sentence case, untracked. No capitals, no letter-spacing.
- Fonts load from Google Fonts in `accounts/base.html`; system sans is the fallback.

## Surfaces

- Radius 0 everywhere.
- A plate is white with a 2px ink border. The hard offset shadow (`--shadow-card`, no blur) is reserved for the main object on a page: the auth panel, the order card, the contract action panel, gig cards, the invoice paper. Linked cards swap the offset to ink on hover.
- Lists are ruled rows (2px ink on top, 1px rule between), not cards.
- Never a card inside a card.

## Layout

- Page width 1160px, centred; gutters 64px, 24px under 60rem, 16px under 40rem.
- Top bar: wordmark left, text links, one filled action. Under 900px the links fold into a Menu button.
- Spacing uses the `--space-*` scale only.
- Detail pages use a main column and a 20rem side panel; the panel sticks on desktop and stacks under 64rem.

## Components

- Primary button: ink fill, paper text, 44px high. Hover turns rust. Outline button: 2px ink border. Text link: underline, rust on hover.
- Inputs: square, white plate, 1px ink border, 2px rust-toned focus ring (`--color-focus`).
- Status chips: square, 1px border, sentence-case text.
- Empty states: a short rust rule, one heading, one sentence, one action.
- Flash messages: success, error and warning variants with a border and tint.

## Voice

Plain and specific. No em dashes, no arrows on buttons, no slogans. Titles read "Page | SecurePay". Demo payments are always called demo or simulated.

## Accessibility

- Text contrast 4.5:1 or better in both themes.
- Every interactive element has a visible `:focus-visible` ring and hover, active and disabled states.
- A skip link is the first tab stop; the mobile menu closes on Escape.
- Motion is limited to a 120ms colour or shadow change; `prefers-reduced-motion` is honoured in `base.css`.
