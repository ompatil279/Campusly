# Upload security

Uploads accept PDF, PNG, JPEG, TXT, WebM and MP4 up to 5 MB. The server checks the category, filename and basic content signatures before storage. Downloads require authorization and use attachment disposition and nosniff.

Run `python -m unittest discover -s tests -v` from the repository root. The upload screening tests exercise valid headers and rejected mismatches without starting the database. They do not establish that a file is structurally valid or safe.

Only share original or authorized learning materials. Do not upload assessed work for another student to submit. Signature screening is not malware scanning, copyright verification or full parsing. Before public deployment, evaluate isolated scanning, storage quotas, abuse reporting and end-to-end authorization tests. Do not send private files to external scanners without consent.

Reference: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html

## Download privacy

The handler reads file metadata first and checks the session and room or project permissions before selecting the body in the same transaction. Responses request private, no-store handling. Recipients can still save downloaded copies.

The download tests use the real SQLite schema in memory with synthetic sessions and a stub HTTP response. They cover room membership, drafts, invitations, published references, missing files and unsigned requests. They also check that denied requests never read the content column. Browser and network behavior require separate integration testing.
