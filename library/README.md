# Additional Ukrainian medical readers

Verified deployment: GitHub Actions run 51666650380, 2026-12-24. Preserve the existing site plus `rockwood/`, `nonunion/` and `_reader_pdfjs/` on every future full Pages deployment. Each book has its own UI, local storage keys, source SHA-256, links, searchable native vector blocks, and `assets-index.json` with every published file hash. The underlying complete PDFs are private; the temporary Drive copy permissions were closed and verified after transfer.

## Safe maintenance

Use the newest fully verified Pages artifact (`github-pages`) as the baseline when available; do not restore or rerun older pre-library artifacts without preserving the published paths above. If the artifact has expired, retrieve each live book's `assets-index.json`, copy only the indexed published browser files and compare lengths and SHA-256, and retain `_reader_pdfjs/` from the matching shared Manual PDF.js asset index. Verify existing baseline hashes, link targets, page count and live rendering on mobile and desktop. The verified native staging artifact is not the private master file. Do not reopen any private PDF sharing without new user authorization.

- https://famous37.github.io/ao-fracture-reader/rockwood/ao/?v=reader-722
- https://famous37.github.io/ao-fracture-reader/nonunion/ao/?v=reader-722
