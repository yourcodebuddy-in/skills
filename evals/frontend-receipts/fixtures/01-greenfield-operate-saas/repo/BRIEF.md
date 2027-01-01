# LedgerDesk — B2B Invoice Operations Brief

Build a self-contained static HTML/CSS/JS operations dashboard in `index.html` + `styles.css` + `app.js`.

## Requirements
- Dense B2B accounts-payable workspace (`operate` surface)
- KPI summary strip with tabular numerals (`font-variant-numeric: tabular-nums`)
- Filterable invoice table with sticky header, search, status tabs synced to URL query params, and bulk select/archive bar
- Add-invoice drawer/modal using native `<dialog>` (`showModal()`) with asymmetric validation (validate on blur, revalidate on input)
- Destructive delete confirmation (Tier 2/3)
- Light and dark mode toggle (`data-theme` or `.dark`)
- Clean mobile collapse at `390px` with zero horizontal overflow
