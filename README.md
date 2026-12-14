# Routiflex website

Routiflex is an Android routine planner by Vantage Data Media. When your day changes, you can set a finish time, preview a shorter routine and keep the steps that matter.

The current `index.html` is a temporary coming soon page. Keep Vantage Data Media as plain text throughout the website, including the footer.

## Website brief

- Lead with a concrete example. A shift starts early and the user needs to fit a morning routine into less time.
- Show how full and short routines, the gap planner, reminders and routine history work. Use approved screenshots with demo data and descriptive alt text.
- Include a help section and a permanent footer link to the [Routiflex privacy policy](https://nze-jerry.github.io/routiflex-privacy/). The existing policy is maintained separately. Keep its address unchanged.
- Verify features against the current app before publishing. Add a store button only when a public listing is available.
- Use the app’s navy, warm paper and mint colours. Check keyboard navigation, mobile layouts, zoom and contrast.

## Development and hosting

For the static site, edit `index.html` in the repository root and relative asset paths. Preview locally with `python -m http.server 8000` and open http://localhost:8000/. Document any different build steps here.

Check the site under a subdirectory as well as at the domain root. GitHub Pages would normally serve this repository at `/routiflex-website/`. Hosting under `/routiflex-privacy/website/` would require a separate deployment into the policy site. Preserve the policy’s root page.

Keep app source, signing files, private test links, personal data and credentials out of this public repository.
