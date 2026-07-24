# Full audit checklist — ת"י 5568 / WCAG 2.1 AA

Organized by the four WCAG principles. Items marked **[M]** require manual
verification — automated tools cannot confirm them. When auditing, walk every
section; when building, use this as the definition of done.

## Table of contents

1. Perceivable (ניתן לתפיסה)
2. Operable (תפעולי)
3. Understandable (מובן)
4. Robust (יציב)
5. Manual walkthrough script
6. Common Israeli-site pitfalls

---

## 1. Perceivable (ניתן לתפיסה)

**Text alternatives (1.1.1)**
- Every `<img>` has `alt`. Informative → describes function/content; decorative →
  `alt=""` (and ideally `role="presentation"`); complex charts → short alt + longer
  text description nearby or via `aria-describedby`.
- **[M]** Alt text is actually meaningful — "image", "logo1", filenames are failures.
- Icon fonts / inline SVG used as controls have accessible names (`aria-label`,
  `<title>` + `aria-labelledby`, or visually-hidden text).
- CAPTCHA has an alternative modality (or is replaced with a non-visual challenge).

**Time-based media (1.2.x, level AA)**
- **[M]** Pre-recorded video has synchronized captions (כתוביות בעברית לתוכן עברי) (1.2.2);
  live video with speech has captions (1.2.4).
- **[M]** Audio-only content has a transcript; video-only content has a text or audio
  alternative (1.2.1).
- **[M]** Pre-recorded video has audio description of important visual information not
  conveyed by the soundtrack — or a full media/text alternative (1.2.3, 1.2.5). Videos
  where the narration already describes everything visible satisfy this.

**Adaptable (1.3.x)**
- Semantic structure: headings (`h1–h6`) reflect real hierarchy; one `h1` per page;
  no skipped levels.
- Lists are `<ul>/<ol>/<dl>`, tables are `<table>` with `<th scope>` (layout tables
  avoided; if unavoidable, `role="presentation"`).
- Form inputs associated with labels (`<label for>` or wrapping label);
  radio/checkbox groups in `<fieldset><legend>`.
- Reading order in DOM matches visual order (1.3.2). Don't use CSS `order`/absolute
  positioning to create a visual order that contradicts DOM order.
- Instructions never rely on sensory characteristics alone ("לחצו על הכפתור העגול
  מימין") (1.3.3).
- Orientation not locked (1.3.4). Inputs collecting personal data carry
  `autocomplete` attributes (1.3.5).

**Distinguishable (1.4.x)**
- Color is never the only carrier of information (1.4.1) — links inside body text are
  underlined or otherwise distinguished beyond color.
- No auto-playing audio > 3s without pause/stop (1.4.2).
- Contrast: text ≥ 4.5:1; large text (≥ 24px / ≥ 18.66px bold) ≥ 3:1 (1.4.3).
  UI components and meaningful graphics ≥ 3:1 (1.4.11).
- Text resizes to 200% without loss of content or function (1.4.4); page reflows at
  320px width without horizontal scrolling (1.4.10).
- No images of text where real text can do the job (1.4.5).
- Text spacing overrides (line height 1.5, paragraph 2em, letter 0.12em, word 0.16em)
  don't break the layout (1.4.12).
- Content that appears on hover/focus (tooltips, menus) is dismissible (Esc),
  hoverable, and persistent (1.4.13).

## 2. Operable (תפעולי)

**Keyboard (2.1.x)**
- **[M]** Every interactive element reachable and operable with keyboard alone: Tab /
  Shift+Tab / Enter / Space / arrows for composite widgets.
- No keyboard traps (2.1.2) — you can always Tab out; modals close with Esc.
- No single-character shortcuts that can't be turned off/remapped (2.1.4).

**Enough time (2.2.x)**
- Session/content timeouts: user can extend or disable (2.2.1).
- Anything moving/auto-updating > 5s has pause/stop/hide (2.2.2) — carousels
  especially.

**Seizures (2.3.1)**
- Nothing flashes more than 3 times per second.

**Navigable (2.4.x)**
- Skip link to main content, first in tab order (2.4.1). Landmarks (`main`, `nav`,
  `header`, `footer`) present.
- Unique descriptive `<title>` (2.4.2). Focus order is logical (2.4.3).
- **[M]** Link text meaningful out of context — no bare "לחצו כאן"/"קרא עוד" without
  accessible-name disambiguation (2.4.4).
- More than one way to find pages: menu + search or sitemap (2.4.5). On a small site
  whose navigation already lists every page, the nav itself satisfies this — don't
  bolt on a search box just for the checkbox.
- Headings and labels are descriptive (2.4.6). Focus indicator always visible (2.4.7).

**Input modalities (2.5.x)**
- Gestures have single-pointer alternatives (2.5.1); actions trigger on `up` event,
  not `down` (2.5.2).
- Accessible name contains the visible label text (2.5.3) — critical for voice
  control users.
- Motion-based activation has a UI alternative (2.5.4).

## 3. Understandable (מובן)

- `<html lang>` correct (3.1.1); inline language changes marked with `lang` (3.1.2).
  Hebrew pages also need `dir="rtl"`.
- Focus/input never triggers unexpected context change — no auto-submit on select
  change, no popup on focus (3.2.1, 3.2.2).
- Navigation consistent across pages (3.2.3); same components labeled consistently
  (3.2.4).
- Form errors: identified in text, field indicated (3.3.1); labels/instructions
  provided (3.3.2); correction suggested when possible (3.3.3).
- Legal/financial submissions are reversible, checked, or confirmable (3.3.4).

## 4. Robust (יציב)

- Valid, parseable HTML — no duplicate IDs, properly nested tags. (Formally 4.1.1,
  which is deprecated in WCAG 2.2; duplicate IDs still break things in practice
  through 4.1.2/1.3.1 whenever labels or ARIA reference them — fix them regardless.)
- Every UI component exposes name, role, value/state (4.1.2) — custom widgets need
  correct ARIA (or better: replace with native elements). ARIA references
  (`aria-labelledby`, `aria-describedby`, `aria-controls`) point to existing IDs.
- Status messages announced without focus via `role="status"`/`aria-live` (4.1.3).

## 5. Manual walkthrough script

Run this on every distinct page template after automated checks pass:

1. **Unplug the mouse.** Tab through the whole page. Can you see where you are at all
   times? Can you reach and operate everything — menu, search, forms, modals,
   carousel controls? Can you always get out?
2. **Open every modal/menu.** Focus trapped inside? Esc closes? Focus returns to
   trigger?
3. **Zoom to 200%** (and viewport 320px). Anything clipped, overlapped, unusable?
4. **Submit every form empty / with bad data.** Are errors announced, described in
   text, linked to fields? Can you fix and resubmit by keyboard?
5. **Screen-reader spot check** (NVDA/VoiceOver, or careful accessibility-tree
   inspection when no SR is available): do custom components announce sensible name +
   role + state? Do images read sensibly? Is the reading order sane?
6. **Play every video.** Captions present and accurate?
7. **Open the accessibility statement page.** Is it reachable from the footer of
   every page? Are the contact details real?

## 6. Common Israeli-site pitfalls

- RTL layout built with physical CSS properties breaks when English content appears —
  use logical properties (`inline-start`/`inline-end`).
- Phone numbers/emails inside Hebrew text display scrambled — wrap with
  `dir="ltr"` span or `<bdi>`.
- Hebrew form validation messages generated by browser defaults may appear in the
  OS language — provide explicit Hebrew error text.
- Google Maps embeds, payment iframes, and appointment-booking widgets are part of
  your service: verify they're accessible or provide an accessible alternative
  channel (phone/email) documented in the accessibility statement.
- Fonts: some decorative Hebrew webfonts have poor letterforms at small sizes —
  verify readability and contrast.
- Accessibility widget installed instead of actual fixes — flag it: it does not
  satisfy the law (see references/legal.md).
