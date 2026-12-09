# AO Reader — Native PDF preview

The official PDF.js legacy generic viewer (6.5.438) renders the original PDF on demand. The PDF is not converted to static page images. Its SHA-256, page count, and sampled text layer are checked before tests. The existing public reader and the main branch are unchanged.

The preview workflow uses the existing shared Google Drive source; if public download is disabled it stops, rather than changing sharing permissions. It deliberately does not publish the book or expose a downloadable build artifact. The reader's display settings and bookmarks are local to the browser. Hidden download/print buttons do not prevent a determined reader from obtaining the PDF once it is hosted publicly. Public deployment should be enabled only after successful tests and with appropriate publication rights.
