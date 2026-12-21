# AO Reader R3

The deployment workflow reads only AO-R3-cover722.zip from the existing unpublished import draft. Keep the release in draft state. The archive contains only Pages assets. Never add source.pdf, safe.pdf or build output to Git. The private source is checked by SHA-256 in prepare.py. Build outside the checkout with the repository in repo/, the previous native manifest in old.json, PDF.js 6.5.438 legacy distribution in dist.zip and R3 in source.pdf.

```sh
mkdir -p site/pages site/search site/links
python repo/r3/prepare.py
python repo/r3/raster.py
python repo/r3/assemble.py
python repo/r3/finish.py
python -m http.server 8124 -b 127.0.0.1 -d site &
python repo/r3/test.py http://127.0.0.1:8124
(cd site && zip -q -r -1 ../AO-R3-cover722.zip .)
sha256sum AO-R3-cover722.zip
```

Requires PyMuPDF, DejaVu Sans, Pillow, Playwright and Chromium. Each rebuild randomizes block owner passwords. Pin the new archive digest before deployment. Use #s=507 for a printed label, #p=541&r=3 for an R3 sheet. Unversioned #p values and previous local bookmarks are mapped by chapter start and offset, approximately where pages were reflowed. Keep the original storage keys intact.
When repacking, also pin the SHA-256 of the first PDF block and classic cover in test_cover.py.
