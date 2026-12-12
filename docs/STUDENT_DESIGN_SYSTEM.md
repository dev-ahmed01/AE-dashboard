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

## Reference refinement
Use the original Accom account screenshot for the founder letter, portrait and three question titles. Question bodies are new navigation-oriented copy, not recovered legacy text. The supplied portrait is cropped to a local asset. The profile follows the BoardUI AI Profile cover/avatar pattern with completion based on six actual fields. Internship cards follow the supplied Internshala square listing layout and Kobra Card, using the three existing Accom programmes rather than publishing fictitious hiring, salaries or placements. Active and completed cards use actual API records. Earnings follow BoardUI Stat Cards and EvilCharts segmented bar patterns: signup cashback, booking cashback, group discount, rebooking cashback, internship stipend. Only booking-linked cashback is represented in the current backend; other categories show an unknown amount (dash). The confirmed summary is approved plus paid booking-linked cashback, not a bank balance. Help has a standalone search pill and no section heading. Remove account breadcrumb and sidebar user block globally. Arc UI Accordion and Bencho Glow Accordion inform the original expanding disclosures. No premium source copied.

## Student polish
Founder portrait and attribution on the left, original message on the right; no founder heading. Profile uses one full-width form. Internship tiles are compact, with the existing approved wordmark and actual published earning limits from https://accombyemlen.com/ (£500/£400/£200 per month maximum respectively), UK programme location, and duration to be confirmed. Details dialog preserves the existing register-interest endpoint. Earnings hero uses white with Accom wordmark, red/yellow linework and dot accent; payout promo removed. Global student canvas uses low-contrast dots and warm brand accent. No new runtime dependencies or data migration.

## Reference-led layout revision
References reviewed: https://inspiration.vasa.works/item/website-sections/mercury-about-page-section-story (portrait beside a readable editorial narrative), https://uiarc.dev/components/accordion (compact animated disclosure), https://www.boardui.com/components/finance-dashboard (financial summary and structured detail). Use the original founder portrait and all existing message and question copy; compose a single full-width letter with a quiet warm portrait area and unified question list below, rather than competing cards. Keep earnings as two aligned panels, with a solid navy cashback header, white status rows and structured ledger. Remove yellow heading ornaments on every student page. Original local adaptations; no paid library source or new runtime dependencies. Retain existing financial semantics and unknown balances.

## Stacked earnings and spaced announcement
References: https://dashboardcn.com/docs/blocks (balance and metric strip), https://shadcncraft.com/blocks/pro-application/dashboard-finance (coherent financial overview), https://pano.vasa.works/item/website-sections/rhetorich-customer-featured-testimonial-design (portrait-led editorial composition). Adapted to Accom tokens: one shallow full-width navy summary with three status values alongside confirmed cashback; five compact cards below, responsive wrapping. Founder message remains intact, with no tinted dividing panel, more portrait/text breathing room and separately spaced disclosures. Compact-height rules retain normal document scrolling for accessibility and keep the 1280x660 regression. Unknown earnings remain dashes; no API changes.

## Open editorial welcome
Replace the announcement's enclosing card and stacked FAQ rows with an open portrait-led letter, typographic quote and three independent expandable opportunity tiles. Reference: https://pano.vasa.works/item/slide-decks/patagonia-impact-report-2025--slide-03 (editorial founder portrait and pull quote), https://brand.mcmaster.ca/guidelines_introduction/web-guidelines/ (welcome and responsive featured cards). Preserve the current text, original portrait, routes and disclosure behavior. Desktop is compact enough for the 1280x660 check; mobile stacks without clipping. Other pages and backend unchanged.
