# Restoring the complete top-10 evidence pack

Every distinct downloaded file is stored once under `blobs/<sha256>/`.  Each
entry's `FILES.json` maps its original relative path to the canonical blob.
Byte-identical submissions therefore share one blob but remain separately and
explicitly listed for all ten ranks. Competition inputs and auxiliary
dataset/kernel files are mapped separately in `supporting_files`; skipped
auxiliary sources remain explicit in `supporting_sources` rather than being
silently treated as downloaded.

To restore an entry, copy each referenced blob to its original `path` beneath a
fresh workspace.  Files marked `unpacked_submission` also identify their raw
`submission.zip` container and member name; extracting that ZIP recreates them
without storing a second copy.

Run `python -m vqcc.top10_evidence verify --stage-dir <this-directory>` to
re-hash every blob and validate every entry reference.
