# Campusly design system

The shared style sheet defines type, forms, navigation and modal behavior. campus.css extends it with white surfaces, #F5F7FA backgrounds, #101828 headings, #E4E7EC borders and #0066FF highlights. Small interactive text uses deeper blue. Dark mode uses #090D16 and #121826. Inter and Manrope fall back to local system fonts. No font or tracking requests are needed.

The landing illustration uses CSS shapes and bundled Lucide icons. It describes actions, never synthetic marketplace activity. Pointer tilt is disabled under reduced motion. Cards use rounded corners and subtle elevation. At phone widths the navigation collapses into a menu. Keep input labels visible and use text alongside status colors.

## V2 baseline

Two sets of root variables compete in style.css and campus.css. Consolidate shared tokens in style.css. Preserve readable action labels, visible keyboard focus, reduced motion and the original system font fallback. Compare against [the baseline](docs/v2/baseline.png).
