# Share the real WebKit session registration steps

Source-only WPE WebKit 2.54.5 refactoring after the published native cohort patches ending in Wing main 1ddb338b91abe2ea5aaec00798575b1cc7878e7d. Verify registration-base.sha256 and apply session-registration.patch.

The existing NetworkProcessProxy request now obtains its real connection parameters through a single private helper. It still uses the original WebProcessProxy page identities, shared preferences, cookie first parties, WebArchive state, CORS patterns and third-party cookie settings. The NetworkProcess splits its existing registration into two private functions: registering the actual newly created server connection with first-party rules, and completing the page/CORS/storage registration. The legacy call creates the same pair, handles its failure, determines the same cookie policy, responds with the existing handle, and performs the same finalization in the same relative order. No new message, descriptor transfer, session permission, network access, site-isolation change or alternate transport is added.

A subsequent private status-only handshake will need to reuse these exact steps with the exact selected session and pre-inherited endpoint, after the normal process lifecycle and authorization. This commit does not implement that handshake.

## Verification
All four preimage hashes match and the delta dry-applies to all four files. The check-refactor.py script inlines the extracted functions textually and compares the originals byte-for-byte; the old UI and NetworkProcess implementation is recovered unchanged, including completion ordering. Run with the preimage and patched source roots as arguments. This is a source comparison; neither full WPE translation unit compiled nor browser network/page execution is claimed. The existing full configuration blocker remains.
