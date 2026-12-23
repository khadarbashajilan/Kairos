---
name: kairos-layout
description: Maintain the ThemeWagon-inspired Kairos layout when editing Auth, the Notes board, or the open note.
---

# Kairos frontend layout

- Use [Shadcn Admin](https://themewagon.com/themes/shadcn-admin/) as the layout reference. Kairos implements its own centred auth screen and sticky-note board in React and vanilla CSS.
- Keep the Auth form as the primary content. At narrow widths, place the brand above the form. In Notes, show either the board or one open note, and keep a way back on every device: with a keyboard, a click outside or Enter saves and closes, and Escape discards. Touch screens show Back and Save note buttons.
- The landing page shows the 3D planet. It is the only page with 3D or a gradient. Auth is the shared top bar with one centred form and no decoration. The Notes workspace is a board of square sticky notes on flat `--canvas`. The first square, a dashed outline with a plus, starts a new note. An open note is one large sticky in the same colour. Use only the three `--sticky-*` papers. `.sticky` redefines the colour tokens so controls inside it turn dark. No gradient and no 3D. Sky colours are in `client/src/shared/world/world.css`, and all other colours are tokens in `client/src/styles/base.css`.
- Use the shared colour tokens, Geist typography, and button variants. Give each view one primary action and make every other action a secondary button. Actions are never bare text.
- Verify Auth, the board and an open note, with a mouse and with touch, at desktop and mobile widths before finishing a layout change.
