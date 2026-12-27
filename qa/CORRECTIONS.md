# Proposed correction and withdrawal procedure

The publisher owns release decisions. A second reviewer verifies safety corrections and the spoken result. Record approval privately. A missing reviewer blocks reissue. Do not delay removal of a confirmed hazard while preparing a replacement.

1. **Classify.** For conflicting safety advice or sensitive disclosures, immediately pause scheduled republication and withdraw affected content under publisher authority. For unresolved timing, missing speech or ambiguous instructions, hold the affected release for review. For a harmless typo, correct the existing item after checking all copies.
2. **Contain.** Record the episode ID, date, affected revision and reason privately. Prepare a clean staged catalog excluding the affected JSON entry, RSS item, HTML section and MP3 together. Ensure the upstream source cannot silently restore it. Preserve unrelated episodes. If prior issues block a normal release, use a separately reviewed emergency withdrawal that confirms the removal and no unrelated changes. Record outstanding failures. Never mark a failing audit as passed.
3. **Notify.** Put a dated correction at the top of the site and in the feed for material errors. Identify the week, safe replacement guidance and what to do with old downloads. Use a distinct permanent GUID for a standalone correction. If the feed requires audio, publish a reviewed spoken notice with a new enclosure. Extend the current weekly-only validator and tests before adding a new notice format. Use approved listener channels when available. Avoid repeating private details.
4. **Replace.** Rebuild from corrected source. Have a second reviewer compare the complete script, numbers, negations, voices and ending to the replacement recording. Keep the existing GUID for metadata-only fixes. Give a materially revised recording a distinct stable ID, GUID and versioned audio URL. Link the correction to its predecessor. Do not reuse an unsafe URL. Extend the weekly ID rules before emitting versioned IDs.
5. **Verify.** Check the staged JSON, RSS, HTML, recordings and notice, then deploy together. Fetch the live page, feed, new audio and old direct URL. Check a fresh client and a previously subscribed client. Confirm the old URL no longer supplies the affected recording. If verification fails, retain the withdrawal and revert only to a known safe version. Recheck after the next scheduled publish.
6. **Close.** Record dates, evidence, reviewer, action, replacement ID, notice location, live checks and outstanding cache risk. Git history, offline copies, mirrors, podcast apps and caches may retain removed material. A feed edit cannot recall downloads.

| Date | Episodes | Proposed action | Verification |
|---|---|---|---|
| 2026-12-27 | W37, W40, W43, W44, W52 | Withdraw and issue [notice](REVIEW.md) | Pending publisher action and independent review |
| 2026-12-27 | W41, W42, W45 | Hold for timing review | Source evidence pending |
