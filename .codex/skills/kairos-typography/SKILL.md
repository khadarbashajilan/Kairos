---
name: kairos-typography
description: Apply and maintain the shared font when changing Kairos frontend typography, adding screens, or adapting UI components.
---

# Kairos frontend typography

- Kairos uses [Geist Variable](https://fontsource.org/fonts/geist), self-hosted through `@fontsource-variable/geist` in `client/src/app/main.tsx`. Use its normal variable weights for the interface and note content.
- Set the frontend font stack through `--font-ui` in `client/src/styles/base.css`. Keep `system-ui, sans-serif` as the fallback. Headings, branding, controls, and Notes should inherit the shared family or use the same variable.
- Verify the browser loads the intended face on Auth and Notes, including form controls and the note editor. Run `npm run lint` and `npm run build` from `client/`.
