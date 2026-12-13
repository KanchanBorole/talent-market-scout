# Sample run provenance

`clear_request` and `ambiguous_request` are captured from successful live Adzuna Jobs API responses. Each JSON file preserves the normalized source postings, Adzuna job IDs, source URLs, available salary fields, request metadata, and UTC retrieval time. The ambiguous run records its clarification questions and same-thread answers. No fixture records are included in these two reports.

Regenerate with `python scripts/generate_live_samples.py`; the live runner validates both runs before replacing any sample files.
