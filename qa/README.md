# Weekly podcast review

- [December 27 findings and draft listener notice](REVIEW.md)
- [Proposed correction procedure](CORRECTIONS.md)
- [Machine-readable review of the December 26 snapshot](2026-12-27.json)

Use Python 3.10+ and FFmpeg with MP3 decoding and the silencedetect filter. Tests also use FFmpeg's sine source and MP3 encoder. Run in an English locale with UTF-8. No packages or network access are required.

```sh
python -m unittest discover -s qa -v
python qa/check.py /path/to/complete-staged-site > /private/path/review.json
```

Run against an immutable staging directory before deployment. Use a new private report path per attempt outside the public site. The checker reads files and emits JSON on stdout. It never promotes, deletes or edits a release. Missing or malformed reports, nonzero exit or failed checks should stop normal publication and leave the last verified release intact. This requires wiring in the upstream publisher. The current archive fails, so installing this as a mandatory check today would stop new releases until existing findings are resolved.

## Contract

Schema 1 records the UTC start, validator version, artifact hashes, catalog checks and one entry per episode. Each entry includes the UTF-8 script and MP3 SHA-256 digests, decoded seconds and pause count where available. Check names in failed are reason codes. True means passed, false means failed, unavailable means evidence was missing. On a fatal input error, error gives the exception class and later records may be absent. Treat a partial report as failed. Exit 0 requires all performed checks to pass. Exit 1 means review required. Publication is always not_evaluated.

The checker assumes the current six Sunday–Friday meals, ISO week IDs, UTC dates, English titles, whole-minute display, host labels, fixed RSS footer and GitHub Pages URLs. JSON supplies the comparison fields. It checks order, episode references, inventory, exact enclosure bytes, decoded duration within one second, script suffix and day names, plus pauses of at least two seconds below −45 dB. A pause requires review and may be intentional. The HTML parser targets the current static template. The checked-in footer is exact, including its initial blank lines.

A named weekday alone cannot prove the correct meal was covered. A punctuated ending cannot prove the last turn is present. Matching files can repeat the same unsafe instruction. Script approval, claim verification, private input screening, spoken-word comparison and release approval remain separate. There is no generator or deployment hook in this change. The upstream publisher must retain retries and final decisions privately and bind each check to the exact approved inputs. The archived example contains only measurements and digests of already public material.
