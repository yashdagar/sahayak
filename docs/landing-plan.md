# Landing page and deck plan

Goal: a first-time visitor understands Sahayak in five seconds, sees it work, and opens the app in one tap. The same story drives the pitch deck.

## What the research says

Sources: [YC seed deck guide](https://blog.ycombinator.com/intro-to-the-yc-seed-deck), [YC homepage review](https://www.growbo.com/startup-landing-page-critique), [first five seconds](https://www.thevccorner.com/p/win-the-first-5-seconds-the-yc-landing), [dev tool landing pages study](https://evilmartians.com/chronicles/we-studied-100-devtool-landing-pages-here-is-what-actually-works-in-2025), [Supabase teardown](https://landingdoctors.com/teardowns/supabase-com).

- Above the fold answers two questions: what is this, and why should I care. One specific promise, one button.
- Show the product working in the hero (demo or live visual), not a stock image.
- Proof beats claims. A real number with a source, then the team and what it is suited to do.
- One action only. Secondary links stay quiet.
- Open source pages put the repo link and star count in the navbar and keep the run command copyable.
- Deck: title with one line, problem, solution, traction, market, team, ask. Every slide supports one idea.

## Page structure

Static HTML and CSS, no framework, served from `/`. The Flutter app moves to `/app/`.

- Navbar: logo, How it works, Schemes, Open source, GitHub link, and the button Open Sahayak.
- Hero: "Speak. We fill the form." with the Hindi line, one sentence of what it does, button Open Sahayak, secondary Watch the 2 minute demo. Right side: looping phone demo of the real app.
- Proof strip: 1.5 crore over-60 (sourced), under 1% unaided completion and 41% lift with help (J-PAL), three languages, free.
- Problem: the agent, the lost day's wage, the silent name mismatch error. One short story with the real person from the demo.
- How it works: six steps from the deck, each with a real screen.
- Trust: nothing is sent without "haan, bhej do", no Aadhaar stored, CAPTCHA and OTP never solved by us, rules from official criteria rather than model guesses.
- Schemes: the packs that exist today, each with the real eligibility rule in plain words.
- Languages: Hindi, Awadhi, Bhojpuri with a spoken sample.
- Open source: `docker compose up` block with copy button, architecture one-liner, test counts.
- Who it is for: relatives and CSC operators as the channel.
- Final call to action and footer with the hackathon, license and repo.

## Build

- Source in `app/landing/`, copied to the web root by the Dockerfile and the Netlify build, with the Flutter build using `--base-href /app/`.
- Reuse the design tokens (amber `#E8A33D`, ink `#0B0B0C`, paper `#FAFAF8`, Plus Jakarta Sans) and real screenshots from `docs/screens`.
- SEO and share banners move from `app/web/index.html` to the landing page. The invite page keeps working and links to `/app/`.
- Hindi and English toggle, no layout shift, works without JavaScript apart from the toggle and copy button.
- Lighthouse 95+ on mobile, images under 150 KB, system font fallback, respects reduced motion.
- No Netlify deploy until Yash says so.

## Deck changes

- Open with the one-line promise and the demo still, not a title card.
- Move the J-PAL numbers to slide two as the problem.
- Replace feature lists with one real screenshot per idea.
- Add a traction slide: eval set, test counts, live local run on a throwaway account.
- Team slide states why this team can do it.
- Keep market figures bracketed until sourced.
