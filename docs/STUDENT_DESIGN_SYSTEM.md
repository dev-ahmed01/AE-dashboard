# Accom student account design system

## Foundations
The account is a student-facing product, not the admin CMS. Shared semantic tokens live in `apps/web/src/student-design-tokens.css`, with Poppins for controls and body, Bricolage Grotesque for display, Accom red for primary actions, navy ink, white surfaces and a neutral canvas. Spacing uses a 4px scale; rounded cards, fields and pills have dedicated radius tokens. Dashboard density is deliberately tighter than the public marketing website's 80px section rhythm.

## Component selection and application
- **BoardUI Sidebar / Stat Cards / Account Settings:** floating sidebar with compact selected navigation and account identity; settings panels and amount-first metric tiles.
- **Arc UI Form Field / Password Field / Empty State / Accordion:** accessible form labels, input focus, reveal controls, animated disclosure, compact empty states and inline feedback.
- **Kobra Item / Card / Button / Badge:** rectangular listing rows with icon surfaces, contextual status and restrained press feedback.
- **Bencho Line Sidebar / FAQ Accordion / Password Reveal:** short transitions, navigation feedback, animated disclosure and reveal affordances.
- **EvilCharts Bar Chart / Legend:** record-count segmented status visualization for actual cashback records only. No generated earnings, trends, or financial amounts.
These are original local React/CSS adaptations of documented visual patterns; no paid source has been copied or third-party runtime dependency added.

## Rules
All nine original student sections stay available, with route names and backend endpoints unchanged. No prototype account or fabricated student data. Profile prose and redundant programme and tenancy footnotes are removed; FAQ answers, founder's note, errors and necessary unavailable states remain. Google/Apple stay signup-only visual controls. Bank details cannot be submitted without secure storage. Earnings show zero for an empty known cashback category and a dash for untracked or unknown amounts. Mobile navigation collapses into a menu; desktop uses a sticky sidebar. Honor reduced motion and use accessible names even when auth labels are visually hidden.

## References
https://www.boardui.com/components/sidebar
https://www.boardui.com/components
https://uiarc.dev/components/accordion
https://uiarc.dev/docs
https://kobra.systems/components
https://bencho.dev/
https://evilcharts.com/docs/recharts/components

## Verification
The isolated browser account journey captures every page at desktop and mobile sizes, checks the eight-character password warning, mobile navigation, FAQ search and unavailable bank control. Production release continues to require existing CI and recovery gates.
