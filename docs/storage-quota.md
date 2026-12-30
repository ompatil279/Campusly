# Attachment storage quota

Each authenticated uploader may store up to 100 attachments and 100 MB (decimal bytes) across project and room files. The existing 5 MB individual limit remains. The check and insert share the existing SQLite write transaction. Existing files are not deleted; accounts over quota cannot add files until usage falls below the limits. GET /storage returns only the signed-in user's usage and limits. No frontend change is included.

Run python -m unittest discover -s tests -v. Quotas limit individual accounts, not total database size or abuse by many accounts. Malware scanning and browser integration remain separate.

Reference: https://cornucopia.owasp.org/taxonomy/asvs-4.0.3/12-files-and-resources/01-file-upload
