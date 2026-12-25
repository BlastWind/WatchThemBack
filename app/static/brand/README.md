# WatchThemBack logo assets

Put the files in the top folder at the root of the site, and keep `brand/` next to them.

## Add to `<head>`

```html
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<meta name="theme-color" content="#0C0C0E">
<meta property="og:title" content="WatchThemBack">
<meta property="og:description" content="How legislators voted and who funded them">
<meta property="og:type" content="website">
<meta property="og:url" content="https://watchthemback.org/">
<meta property="og:image" content="https://watchthemback.org/og-image.png?v=2">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="WatchThemBack logo: an eye lighting up seats in a chamber">
<meta name="twitter:card" content="summary_large_image">
```

## Add to the header

```html
<a href="/"><img src="/brand/logo-header-on-dark.svg" alt="WatchThemBack" height="32"></a>
```

## Which file to use

| Where | File |
| --- | --- |
| Browser tab | `favicon.svg`, `favicon.ico` (`favicon-16x16.png` and `favicon-32x32.png` are spares) |
| iPhone home screen | `apple-touch-icon.png` (180) |
| Android and installed app | `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `site.webmanifest` |
| Link previews | `og-image.png` (1200 x 630) |
| Site header, 24 to 60 px tall | `brand/logo-header-*.svg` |
| Large, name beside the mark | `brand/logo-horizontal-*.svg` |
| Large, name under the mark | `brand/logo-stacked-*.svg` |
| Mark alone, 120 px wide or more | `brand/mark-*.svg` |
| Mark alone, 32 to 120 px wide | `brand/mark-simple-*.svg` |
| Homepage or loading screen | `brand/mark-animated-*.svg` |
| Social profile | `brand/png/profile-picture.png` (1024) |
| Email, slides, anywhere SVG fails | `brand/png/` |
| Editable icon tiles | `brand/app-icon.svg`, `brand/app-icon-maskable.svg`, `brand/profile-picture.svg` |

`*` is one of:

- `on-dark`: white and red-orange, for dark backgrounds
- `on-light`: black and red-orange, for light backgrounds
- `black` or `white`: one color. The lit seats are solid and the rest are hollow.

## Colors

- Black `#0C0C0E`
- White `#FFFFFF`
- Signal red-orange `#FF4B1F`

These are also in `brand/colors.css`. On white, use the red-orange for shapes and large type, not small text.

The name is saved as shapes, so no font is needed. The typeface is Instrument Sans Bold (SIL Open Font License).
