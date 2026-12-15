"""HTML-101 Module 5: Images, Audio and Video."""

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"


def pg(title, body, extra=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>{extra}
</head>
<body>
{body}
</body>
</html>"""


DOWNLOADS = [
    {"module": 5, "lesson": -1, "path": "files/media/campus.jpg", "asset": "campus.jpg", "title": "Practice image: campus.jpg (800 x 500, original artwork)"},
    {"module": 5, "lesson": -1, "path": "files/media/campus.png", "asset": "campus.png", "title": "Practice image: campus.png (800 x 500, original artwork)"},
    {"module": 5, "lesson": -1, "path": "files/media/campus-small.png", "asset": "campus-small.png", "title": "Practice image: campus-small.png (400 x 250, original artwork)"},
    {"module": 5, "lesson": -1, "path": "files/media/clip.webm", "asset": "clip.webm", "title": "Practice video: clip.webm (2 seconds, original, 11 KB)"},
]

L1 = L(
    "Images: the img Element, Alternative Text, Figures and Image Formats",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- embed an image with `img`, `src`, `alt`, `width` and `height`,
- write alternative text that serves people who cannot see the image,
- caption images with `figure` and `figcaption`,
- choose between JPEG, PNG, WebP, AVIF and SVG for different images.

## The img element

`<img src="campus.jpg" alt="The main building of Riverside Campus" width="800" height="500">` is a void element. The
browser downloads the file named by `src` and draws it. The practice images used in this lesson (`campus.jpg`,
`campus.png`, `campus-small.png`) are supplied as downloads of this lesson: save them next to your HTML file.

- **`src`**: the path to the image, relative to your page, just like a link.
- **`alt`**: the alternative text, shown if the image fails and read aloud by screen readers. **Required.**
- **`width` and `height`**: the image's intrinsic size in pixels. They let the browser reserve space *before* the image
  loads, preventing the page from jumping around (layout shift).

## Writing alt text

Ask: "if the image vanished, what would the reader lose?" and write that.

| Situation | Alt text |
|---|---|
| Informative photo | Describe what matters: `Students at a robotics workshop soldering a circuit` |
| Image that is a link | Describe the destination: `Riverside Campus home page` |
| Purely decorative | Empty alt: `alt=""` so assistive technology skips it |
| Chart or diagram | Short summary plus the data nearby in text |

Do not start with "image of"; the screen reader already announces an image. Do not omit `alt`: a missing attribute makes the
reader announce the file name.

## figure and figcaption

`<figure>` wraps self-contained content (an image, a chart, a code listing) and `<figcaption>` gives it a visible caption.
The caption is part of the document, so it is different from `alt`: both can exist and should not repeat each other.

## Choosing a format

| Format | Best for |
|---|---|
| JPEG | Photographs; small files, no transparency |
| PNG | Screenshots, logos with transparency; larger for photos |
| WebP / AVIF | Modern, smaller files for both photos and graphics |
| SVG | Icons, logos, diagrams: scales without losing sharpness |

## Step by step

1. Save `campus.jpg` in an `images` folder next to your page.
2. Add `<img src="images/campus.jpg" alt="..." width="800" height="500">` and open the page.
3. Wrap it in `figure` and add a caption.
4. Rename the file to something wrong, reload, and look at the alt text shown in the broken image.

## Real-world connection

News sites and shops measure how fast images load; setting `width` and `height` and choosing the right format are
among the first fixes recommended by performance audits. Alt text is also a legal requirement in many countries.

## Key takeaways

- Every `img` needs `alt` (empty for decorative images) and should declare `width` and `height`.
- Use `figure` and `figcaption` for captioned content.
- Pick the format that suits the image: JPEG for photos, SVG for icons and diagrams.
""",
    code=[
        C(
            "A captioned image with alternative text",
            pg("Campus photo", """  <h1>Our campus</h1>
  <figure>
    <img id="hero" src="campus.jpg" alt="Main building of Riverside Campus with a red roof under a blue sky" width="800" height="500" style="max-width:100%;height:auto">
    <figcaption>Figure 1. The main building, seen from the sports ground.</figcaption>
  </figure>
  <p>A decorative divider follows: <img id="deco" src="campus-small.png" alt="" width="40" height="25"></p>"""),
            "A heading, a picture of a small building with a red roof, a sun and green grass and the caption \"Figure 1. The main building, seen from the sports ground.\". A tiny decorative copy of the picture appears inside the paragraph.",
            "The first image's alt text is descriptive; the second is empty because it adds nothing. The caption is visible text, the alt text is not.",
            assets=["campus.jpg", "campus-small.png"],
            expect=[
                "const i = document.getElementById('hero'); await i.decode(); return i.naturalWidth === 800 && i.naturalHeight === 500",
                "document.getElementById('hero').alt.length > 20",
                "document.getElementById('deco').getAttribute('alt') === ''",
                "document.querySelector('figure > figcaption').textContent.startsWith('Figure 1')",
                "document.getElementById('hero').closest('figure') !== null",
                "document.getElementById('hero').getBoundingClientRect().width <= 800",
            ],
            responsive=True,
        ),
        C(
            "What the browser shows when an image is missing",
            pg("Broken image", """  <h1>Missing file</h1>
  <p><img id="broken" src="does-not-exist.jpg" alt="Photo of the science lab" width="300" height="100"></p>
  <p id="note">The alt text is exposed instead of a picture.</p>
  <script>
    document.getElementById('broken').addEventListener('error', function (e) {
      document.getElementById('note').textContent = 'Image failed to load, showing alt: ' + e.target.alt;
    });
  </script>"""),
            "A box with the text \"Photo of the science lab\" instead of a picture, and below it the sentence \"Image failed to load, showing alt: Photo of the science lab\".",
            "This example deliberately points at a file that does not exist, so the browser reports one failed request; the verifier accepts that for this example only.",
            expect_fail=True,
            expect=["await new Promise(r => setTimeout(r, 300)); return document.getElementById('note').textContent === 'Image failed to load, showing alt: Photo of the science lab'",
                    "document.getElementById('broken').naturalWidth === 0"],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Missing `alt`, or filling it with "image" or the file name.
- Using a 4000-pixel photo for a 300-pixel slot.
- Putting text inside images; real text is searchable and scalable.

## Check your understanding

1. What alt text would you give a logo that is also a link to the home page?
2. Why does `width`/`height` matter even when CSS resizes the image?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/img", "The image embed element (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/Structuring_content", "Structuring content (MDN Web Docs)")],
)

L2 = L(
    "Responsive Images: srcset, sizes, picture and Lazy Loading",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- let the browser choose among several image files with `srcset` and `sizes`,
- use `picture` for art direction and modern formats,
- defer offscreen images with `loading="lazy"`,
- explain why one huge image for every screen is wasteful.

## The problem

A phone with a 375-pixel-wide screen does not need the 2000-pixel photo a desktop needs, but one `src` forces everyone to
download the same file. Responsive images offer the browser several files and describe the layout so it can pick wisely.

## srcset and sizes

```html
<img src="campus.png" alt="..."
     srcset="campus-small.png 400w, campus.png 800w"
     sizes="(max-width: 600px) 100vw, 50vw">
```

`srcset` lists candidate files with their real widths (`400w`). `sizes` tells the browser how wide the image will be in the
layout: here "full viewport width up to 600px, otherwise half the viewport". The browser multiplies that by the screen's
pixel density and picks the smallest sufficient file. The `src` remains as a fallback for old browsers.

## picture for art direction and formats

`<picture>` wraps several `<source>` elements followed by one `<img>` (which is always required, carries the `alt` and is the
fallback). A `media` attribute lets you swap to a differently cropped image on small screens; a `type` attribute lets you
offer WebP or AVIF to browsers that support them.

```html
<picture>
  <source media="(max-width: 600px)" srcset="campus-small.png">
  <img src="campus.png" alt="...">
</picture>
```

## Lazy loading

`loading="lazy"` tells the browser not to download an image until it is near the viewport. Use it for images below the fold,
but never for the main image at the top of the page.

## Step by step

1. Start from the previous lesson's `img`.
2. Add `srcset` with two widths and a `sizes` that matches your layout.
3. Open the Network panel in the developer tools, resize the window and reload to see which file is requested.
4. Wrap in `picture` with a `media` source for small screens.
5. Add `loading="lazy"` to a gallery of images lower in the page.

## Real-world connection

E-commerce product pages serve different sizes to phones and desktops and lazy-load galleries. This is one of the largest
single savings in page weight, and search engines reward the speed.

## Key takeaways

- `srcset` + `sizes` let the browser choose a file; `picture` gives you explicit control.
- Always include a fallback `img` with `alt` inside `picture`.
- Use `loading="lazy"` for images that are not at the top of the page.
""",
    code=[
        C(
            "srcset, sizes, picture and lazy loading",
            pg("Responsive images", """  <h1>Responsive images</h1>
  <h2>srcset and sizes</h2>
  <img id="a" src="campus.png" alt="Riverside Campus building" width="800" height="500"
       srcset="campus-small.png 400w, campus.png 800w" sizes="(max-width: 600px) 100vw, 50vw"
       style="width:100%;max-width:800px;height:auto">
  <h2>picture</h2>
  <picture>
    <source media="(max-width: 600px)" srcset="campus-small.png">
    <img id="b" src="campus.png" alt="Riverside Campus, cropped for small screens" width="800" height="500"
         style="width:100%;max-width:800px;height:auto">
  </picture>
  <h2>Lazy</h2>
  <img id="c" src="campus.jpg" alt="Campus in the evening" width="800" height="500" loading="lazy"
       style="width:100%;max-width:800px;height:auto">"""),
            "Three copies of the campus picture under their headings, each scaling to the page width. On a narrow window the first two are served from the smaller file.",
            "`currentSrc` shows which candidate the browser selected. Resize the window and reload to see it change.",
            assets=["campus.jpg", "campus.png", "campus-small.png"],
            expect=[
                "const i = document.getElementById('a'); await i.decode(); return i.currentSrc.endsWith('campus.png')",
                {"js": "const i = document.getElementById('a'); await i.decode(); return i.currentSrc.endsWith('campus-small.png')", "at": "mobile"},
                {"js": "const i = document.getElementById('b'); await i.decode(); return i.currentSrc.endsWith('campus-small.png')", "at": "mobile"},
                "document.getElementById('b').parentElement.tagName === 'PICTURE'",
                "document.getElementById('c').loading === 'lazy'",
                "document.getElementById('b').alt.length > 10",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `srcset` with `w` descriptors but omitting `sizes` (the browser assumes the image is full width).
- Forgetting the inner `img` inside `picture`.
- Lazy-loading the banner image at the top of the page, which delays the first thing visitors see.

## Check your understanding

1. When would you choose `picture` instead of `srcset`?
2. Why is `alt` placed on the `img` and not on `source`?
""",
    links=[(MDN + "Web/HTML/Guides/Responsive_images", "Responsive images (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/picture", "The picture element (MDN Web Docs)")],
)

L3 = L(
    "Audio and Video: Controls, Sources, Captions and Accessibility",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- embed audio and video with `audio` and `video` and the `controls` attribute,
- offer several formats with `source` and control loading with `preload` and `poster`,
- add captions with `track`,
- avoid autoplay problems and embed external video responsibly.

## Native media elements

`<video controls src="clip.webm"></video>` and `<audio controls src="chime.wav"></audio>` need no plug-in. The
`controls` attribute shows the browser's play bar; without it the media is invisible and silent unless a script plays it.

| Attribute | Purpose |
|---|---|
| `controls` | Show play, pause, volume and progress |
| `poster` | Image shown before the video plays (video only) |
| `preload` | `none`, `metadata` or `auto`: how much to download early |
| `muted`, `loop` | Start silent / repeat |
| `autoplay` | Start by itself: browsers block it unless the video is muted; avoid it |
| `playsinline` | Keep video inside the page on phones |

## Multiple sources

Browsers support different formats. Provide several `<source>` elements, each with a `type`, inside the media element; the
browser takes the first it can play. Text between the tags is a fallback for very old browsers.

```html
<video controls width="320" poster="campus.jpg">
  <source src="clip.webm" type="video/webm">
  <source src="clip.mp4" type="video/mp4">
  <p>Your browser cannot play this video. <a href="clip.webm">Download it</a>.</p>
</video>
```

## Captions and transcripts

`<track kind="captions" src="clip.vtt" srclang="en" label="English" default>` adds a WebVTT caption file. Captions help deaf
and hard-of-hearing viewers and everyone watching without sound. Offer a transcript for audio, since an `audio` element has no
visual track. The supplied example video (`clip.webm`) is a two-second original clip; save it from this lesson's downloads.

## Embedding external video

Hosted video (for example a school's channel) is embedded with `<iframe>`, which should carry a `title`, `loading="lazy"` and, ideally,
the provider's privacy-friendly embed address. Remember that third-party iframes may track visitors, so link to the video if you can.

## Step by step

1. Save `clip.webm` next to your page and add a `video` with `controls`, `width`, `poster` and a `source`.
2. Add a `track` with a small WebVTT file.
3. Add an `audio` element with a text transcript below it.
4. Test keyboard use: Tab to the player, press Space and the arrow keys.

## Real-world connection

Online courses (including this LMS) combine video with captions and transcripts. Accessibility law in many regions
requires captions for recorded video, and editors can test them with exactly the `track` element.

## Key takeaways

- Use `controls`; avoid autoplay; supply `poster`, `preload` and several `source` types.
- Add `track` captions and transcripts for accessibility.
- Embed third-party video with a titled, lazy `iframe`, or just link to it.
""",
    code=[
        C(
            "Video with poster, source and captions; audio with transcript",
            pg("Media", """  <h1>Campus tour</h1>
  <video id="v" controls width="320" height="180" poster="campus.jpg" preload="metadata" muted>
    <source src="clip.webm" type="video/webm">
    <track id="t" kind="captions" src="clip.vtt" srclang="en" label="English" default>
    <p>Your browser cannot play this video. <a href="clip.webm">Download it</a>.</p>
  </video>
  <h2>Welcome chime</h2>
  <audio id="a" controls preload="none">
    <source src="chime.wav" type="audio/wav">
    <p>Audio is not supported.</p>
  </audio>
  <p id="transcript">Transcript: a short rising chime plays to welcome visitors.</p>"""),
            "A heading, a small video player showing the campus-tour clip's first frame with a play bar, a heading \"Welcome chime\" with an audio play bar and a visible transcript sentence.",
            "`track` points at a WebVTT file listed in the extra files of this example; Chrome loads it when the video is displayed.",
            assets=["campus.jpg", "clip.webm", "chime.wav"],
            extra_files={"clip.vtt": "WEBVTT\n\n00:00.000 --> 00:02.000\nWelcome to the campus tour.\n"},
            expect=[
                "document.getElementById('v').controls && document.getElementById('v').poster.endsWith('campus.jpg')",
                "await new Promise(r => { const v = document.getElementById('v'); if (v.readyState >= 1) r(); else v.addEventListener('loadedmetadata', r); }); return document.getElementById('v').duration > 1",
                "document.getElementById('v').querySelector('source').type === 'video/webm'",
                "document.getElementById('t').kind === 'captions' && document.getElementById('t').srclang === 'en'",
                "document.getElementById('a').controls && document.getElementById('a').preload === 'none'",
                "document.getElementById('transcript').textContent.startsWith('Transcript')",
                "getComputedStyle(document.getElementById('v')).display !== 'none' && document.getElementById('v').videoWidth > 0",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using `autoplay` with sound; browsers block it and visitors dislike it.
- Providing audio or video content with no text alternative.
- Linking to a 200 MB video file without `preload="none"` or `metadata`.

## Check your understanding

1. Why is `controls` almost always needed?
2. What is the difference between captions and a transcript?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/video", "The video element (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/track", "The track element (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Building a Photo Gallery and Media Page (Three Levels)",
    55,
    r"""
## How to use this lesson

Save the practice files from this lesson's downloads next to your page. Test, then compare with the solution.

## Level 1 - Beginner: a captioned photo

Embed `campus.jpg` with a descriptive `alt`, `width="800"`, `height="500"` and a `figcaption`.

**Success criteria:** `figure` with `img` and `figcaption`; alt text longer than 15 characters.

## Level 2 - Intermediate: a gallery

Build a page with three images in a `ul`; the first is the main image (not lazy), the others use `loading="lazy"`. Every image needs correct
dimensions and unique alt text.

**Success criteria:** three `img` in a list, two lazy.

## Level 3 - Advanced: responsive hero with video

Create a hero image using `picture` (small source for screens up to 600px), then a video with poster and captions track, and a transcript link.

**Success criteria:** `picture` with `source[media]` and fallback `img`; `video` with `poster` and `track`; a transcript.
""",
    code=[
        C(
            "Level 1 solution: captioned photo",
            pg("Campus photo", """  <figure>
    <img id="p" src="campus.jpg" alt="Riverside Campus main building with red roof" width="800" height="500" style="max-width:100%;height:auto">
    <figcaption>The main building.</figcaption>
  </figure>"""),
            "The picture with its caption below.",
            assets=["campus.jpg"],
            expect=["document.getElementById('p').alt.length > 15", "document.querySelector('figure figcaption').textContent.length > 0",
                    "const i = document.getElementById('p'); await i.decode(); return i.naturalWidth === 800"],
            responsive=True,
        ),
        C(
            "Level 2 solution: gallery",
            pg("Gallery", """  <h1>Gallery</h1>
  <ul style="list-style:none;padding:0;display:grid;gap:1rem">
    <li><img src="campus.jpg" alt="Front view of the building" width="800" height="500" style="max-width:100%;height:auto"></li>
    <li><img src="campus.png" alt="The same building as a PNG graphic" width="800" height="500" loading="lazy" style="max-width:100%;height:auto"></li>
    <li><img src="campus-small.png" alt="Small version of the building graphic" width="400" height="250" loading="lazy" style="max-width:100%;height:auto"></li>
  </ul>"""),
            "A heading and three stacked pictures.",
            assets=["campus.jpg", "campus.png", "campus-small.png"],
            expect=["document.querySelectorAll('ul li img').length === 3", "document.querySelectorAll('img[loading=lazy]').length === 2",
                    "new Set([...document.querySelectorAll('img')].map(i => i.alt)).size === 3"],
            responsive=True,
        ),
        C(
            "Level 3 solution: responsive hero with video",
            pg("Campus media", """  <picture>
    <source media="(max-width: 600px)" srcset="campus-small.png">
    <img id="hero" src="campus.png" alt="Riverside Campus" width="800" height="500" style="width:100%;height:auto">
  </picture>
  <video id="v" controls poster="campus.jpg" width="320" height="180" preload="metadata" muted>
    <source src="clip.webm" type="video/webm">
    <track kind="captions" src="clip.vtt" srclang="en" label="English" default>
  </video>
  <p><a href="#transcript">Read the transcript</a></p>
  <p id="transcript">Transcript: Welcome to the campus tour.</p>"""),
            "A full-width hero picture, a video player with poster and a link to the transcript text.",
            assets=["campus.png", "campus-small.png", "campus.jpg", "clip.webm"],
            extra_files={"clip.vtt": "WEBVTT\n\n00:00.000 --> 00:02.000\nWelcome to the campus tour.\n"},
            expect=["document.querySelector('picture > source[media]') && document.getElementById('hero').parentElement.tagName === 'PICTURE'",
                    "const v = document.getElementById('v'); return v.poster.endsWith('campus.jpg') && v.querySelector('track[kind=captions]') !== null",
                    "document.querySelector('a[href=\"#transcript\"]') && document.getElementById('transcript')"],
            responsive=True,
        ),
    ],
)

ASSESS = L(
    "Module 5 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz, then build the assignment using this lesson's practice files.
""",
    quiz=[
        Q("mcq", "Which attribute is required on every img so that screen readers can describe it?", 2, "`alt` supplies the text alternative (empty for decorative images).", options=["title", "caption", "alt", "src"]),
        Q("truefalse", "A decorative image should have alt=\"\".", True, "An empty alt tells assistive technology to skip the image."),
        Q("mcq", "What do `width` and `height` on an img help prevent?", 0, "They let the browser reserve space, preventing layout shift.", options=["Layout shift while loading", "Slow servers", "Missing captions", "Wrong colours"]),
        Q("multi", "Which elements are valid children of `picture`?", [0, 2], "A `picture` has `source` elements and a final `img`.", options=["<source>", "<p>", "<img>", "<track>"]),
        Q("short", "Which attribute defers loading of an image until it is near the viewport?", "loading=lazy", "`loading=\"lazy\"`."),
        Q("mcq", "Which element adds a caption file to a video?", 1, "`track` points to a WebVTT file.", options=["<caption>", "<track>", "<subtitle>", "<source>"]),
        Q("fill", "The attribute that shows a play bar on a video is called ____.", "controls", "Without `controls` the media has no visible interface."),
        Q("debug", "A page has `<img src=\"photo.jpg\">` and a screen reader says \"photo dot jpg\". What is missing?", "The alt attribute", "Without `alt` the reader announces the file name."),
    ],
    assignment=A(
        "Build a media-rich event page",
        "Create `event.html` for a college open day using the practice images and the clip.",
        ["A `figure` with a descriptive image and a visible caption.",
         "A responsive hero using `picture` with a media source for small screens.",
         "A gallery of three images in a list; the first not lazy and the rest lazy.",
         "A `video` with `controls`, `poster`, a `source` and a captions `track`.",
         "A visible transcript for the video and a decorative image with `alt=\"\"`.",
         "Every `img` has `width` and `height`."],
        [("Alt text and captions", 25), ("Responsive image techniques", 25), ("Video with accessibility features", 25), ("Performance attributes", 15), ("No console errors", 10)],
        ["Write alt text last, once the image is in place.", "Use the Network panel to see which file loads."],
        C(
            "Assignment reference solution",
            pg("Open Day", """  <h1>Riverside College Open Day</h1>
  <picture>
    <source media="(max-width: 600px)" srcset="campus-small.png">
    <img id="hero" src="campus.png" alt="Riverside College main building on open day" width="800" height="500" style="width:100%;max-width:800px;height:auto">
  </picture>
  <figure>
    <img id="fig" src="campus.jpg" alt="Visitors arriving at the main entrance" width="800" height="500" style="max-width:100%;height:auto">
    <figcaption>Visitors arrive at the main entrance at 9 am.</figcaption>
  </figure>
  <h2>Gallery</h2>
  <ul style="list-style:none;padding:0">
    <li><img src="campus.jpg" alt="The sports ground" width="800" height="500" style="max-width:100%;height:auto"></li>
    <li><img src="campus.png" alt="The library building" width="800" height="500" loading="lazy" style="max-width:100%;height:auto"></li>
    <li><img src="campus-small.png" alt="The canteen" width="400" height="250" loading="lazy" style="max-width:100%;height:auto"></li>
  </ul>
  <p>Decoration: <img src="campus-small.png" alt="" width="20" height="12"></p>
  <h2>Campus tour video</h2>
  <video controls poster="campus.jpg" width="320" height="180" preload="metadata" muted>
    <source src="clip.webm" type="video/webm">
    <track kind="captions" src="clip.vtt" srclang="en" label="English" default>
  </video>
  <p>Transcript: Welcome to the campus tour.</p>"""),
            "An open-day page: hero picture, captioned figure, three-picture gallery, a tiny decorative image and a video with captions and transcript.",
            assets=["campus.png", "campus-small.png", "campus.jpg", "clip.webm"],
            extra_files={"clip.vtt": "WEBVTT\n\n00:00.000 --> 00:02.000\nWelcome to the campus tour.\n"},
            expect=["document.querySelector('figure figcaption') && document.getElementById('fig').alt.length > 15",
                    "document.querySelector('picture > source[media]')",
                    "document.querySelectorAll('ul li img').length === 3 && document.querySelectorAll('ul li img[loading=lazy]').length === 2",
                    "const v = document.querySelector('video'); return v.controls && v.poster && v.querySelector('track[kind=captions]')",
                    "[...document.querySelectorAll('img')].every(i => i.hasAttribute('alt') && i.hasAttribute('width') && i.hasAttribute('height'))",
                    "document.querySelector('img[alt=\"\"]') !== null"],
            responsive=True,
        ),
    ),
)

MODULE = MOD(
    "Images, Audio and Video",
    "Images and alternative text, responsive images, figures, audio and video with captions and accessibility.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
