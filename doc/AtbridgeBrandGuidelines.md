# Atbridge brand integration and theme guidelines

## Supplied assets

The supplied `atbridge-brand-kit` is the authoritative asset source. Runtime copies used by the frontend are in `frontend/public/brand/`:

- `atbridge-logo-horizontal.webp` and `.png` for public headers, email and light surfaces
- `atbridge-logo-white-background.png` for documents and placements that need a white background
- `atbridge-symbol-transparent.png` for compact portal/sidebar marks
- `atbridge-favicon.ico` and `atbridge-apple-touch-icon-180.png` for browser/app icons

The kit contains the approved navy/lime logo treatment. No inverted or CSS-recoloured logo is used. Keep the supplied aspect ratio and do not distort the mark. `BrandLogo` is the shared React component; use `darkSurface` when the transparent logo needs a neutral light backing.

## Official brand tokens

The public brand tokens are declared in `frontend/src/index.css` and are reused by the public site, auth, customer portal and admin portal:

- Navy: `--atbridge-navy` (`#173B8F`)
- Deep navy: `--atbridge-navy-deep` (`#102B68`)
- Lime: `--atbridge-lime` (`#C5F02B`)
- Soft lime surface: `--atbridge-lime-surface` (`#F3F9DD`)
- Soft blue surface: `--atbridge-blue-surface` (`#F4F8FF`)

## Final light-mode palette

Light mode remains the default for new visitors:

| Token | Value | Use |
| --- | --- | --- |
| Page background | `#F8FAFC` | Cool-grey application canvas |
| Surface | `#FFFFFF` | Cards, panels and forms |
| Primary action | `#173B8F` | Buttons and primary navigation |
| Action hover | `#102D70` | Hover state for primary actions |
| Accent | `#C5F02B` | Restrained highlights and public accents |
| Primary text | `#0F172A` | Headings and financial values |
| Secondary text | `#475569` | Labels and supporting copy |
| Border | `#E2E8F0` | Dividers and control borders |

## Final dark-mode palette: Atbridge Midnight

Dark mode uses layered midnight navy surfaces rather than the retired dominant emerald background:

| Token | Value | Use |
| --- | --- | --- |
| Page background | `#0B1220` | Main application canvas |
| Header/sidebar | `#0F192B` | Navigation and persistent chrome |
| Card surface | `#152238` | Cards and primary panels |
| Elevated surface | `#1C2B42` | Nested panels, menus and modals |
| Input surface | `#111C2E` | Inputs, selects and textareas |
| Primary action | `#2548B8` | Contrast-safe dark-mode action blue |
| Primary hover | `#345BD0` | Interactive action hover |
| Accent | `#A8CF38` | Dark-mode contrast-safe lime accent |
| Primary text | `#F1F5F9` | Headings and financial values |
| Secondary text | `#A3B1C6` | Supporting copy and metadata |
| Muted text | `#8493AC` | Low-emphasis metadata where used |
| Border | `#2B3B53` | Subtle dividers and control borders |
| Focus ring | `#A8CF38` | Keyboard focus and input focus |

The dark action blue and lime are accessible variants for dark surfaces; the original logo colours remain unchanged. The documented key text/button checks are above WCAG AA: `#F1F5F9` on `#0B1220` is 17.09:1, `#A3B1C6` on `#0B1220` is 8.61:1, and white on `#2548B8` is 7.78:1.

## Semantic status colours

Status colours are independent from the brand palette and must retain their meaning in both themes:

- Success: verified, approved, paid and completed (`#059669` light / `#34D399` dark)
- Warning: pending, due and requires review (`#D97706` light / `#FBBF24` dark)
- Danger: rejected, failed, overdue and defaulted (`#DC2626` light / `#F87171` dark)
- Information: draft, scheduled and processing (`#2563EB` light / `#60A5FA` dark)

Use text and a status label/icon in addition to colour. Do not use lime or blue as a substitute for a success, warning or error state.

## Implementation conventions

- `ThemeConfiguration` in `frontend/src/types.ts` and `THEME_PRESETS` in `frontend/src/data/themePresets.ts` are the source for configurable theme values.
- `applyThemeConfigurationToDom` maps the active palette to semantic CSS variables. Components should prefer `fs-card`, `fs-input`, `fs-btn-primary`, `fs-header`, `fs-sidebar`, `fs-admin-sidebar` and the `--color-*` variables over new hex literals.
- Light and dark preferences remain client-side and persist through the existing local-storage mechanism. Light is the default; switching survives refresh and route navigation.
- Admin and customer sidebars use navy tokens in dark mode. Active items use a restrained lime indicator or tinted navy surface; lime is not used as a large background.
- Actual A4 document previews remain white where required by the document format, independent of the application theme.
- Use the supplied logo files only. Never apply `filter: invert`, recolour the logo, or create a text replacement.
