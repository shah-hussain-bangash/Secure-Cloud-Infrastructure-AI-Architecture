# Windows WebP compatibility follow-up

Date: 2026-12-18.

Owner-supplied PowerShell results at commit `960e12f2d2a2f28c4a1bc3031607edfb391da1e9`: Git pull and loopback server startup succeeded; 115 tests ran, 114 passed and one image Content-Type assertion failed. The transcript did not disclose the actual returned MIME type.

Correction: the two fixed bundled WebP files now use explicit `image/webp` FileResponse media types instead of relying on platform-specific file extension inference. The original assertion remains unchanged. A new regression check simulates a generic MIME guess, verifies both response media types and checks the WebP container signatures.

Local Linux verification: 116/116 tests passed in 2.428 seconds; mock DOM sign-in check passed. Windows retest and actual browser rendering are pending. No changes to credentials, identity scope or recovery planning.
