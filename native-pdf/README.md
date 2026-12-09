# AO Reader — Native PDF preview

The official PDF.js legacy generic viewer (6.5.438) renders the original PDF on demand. No pre-rendered page images are produced. The original source must be uploaded as `AO_UA_Original.pdf` to the existing **draft** release 474811707. Do not publish that draft. The build validates the exact 305206198-byte file, SHA-256 and 1062-page count, and samples the text layer before browser tests.

The Google Drive source has owner/editor-only download restrictions; the workflow no longer attempts to download it. No Drive sharing changes are required. The preview deliberately does not publish the book or expose a downloadable build artifact. The main branch and public reader are unchanged. Public deployment should be enabled only after successful tests and with appropriate publication rights. Once a PDF is publicly hosted it can be retrieved by a determined reader, even when download/print controls are hidden.
