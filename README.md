# CutGuard

A dependency-free Python CLI for checking whether a proposed **audio** cut lands
inside a transcribed word, too close to one, or somewhere the transcript cannot
reliably cover. Useful for reviewing sports commentary, podcasts and interviews.
No API calls, uploads, downloads or media changes. Requires Python 3.10+.

## Try it

Run from the folder you extracted:

```sh
python cutguard.py examples/words.json 1.30 1.60 1.80 8
```

The example is synthetic. CutGuard flags 1.30 s as inside “crowd”, 1.60 s as
near the end of the word, 1.80 s as between words, and 8 s as unverified.
Run `python -m unittest -v` for the tests.

## Check your edit

1. Export a JSON transcript with **word timestamps** from Whisper
   (use `--word_timestamps True --output_format json`), or export equivalent data
   in the example format. A top-level `{"words": [...]}` is also accepted.
2. Pass the seconds where each audio segment begins or ends, measured on the
   **same source timeline** as that transcript. For edits with multiple
   recordings, run each source independently. Do not pass an output timeline
   timecode or a video-only cut if the audio continues unchanged.
3. Listen to flagged spots before moving or splitting audio. Use `--json` for
   scripts, `--margin 0.12` to configure the word-edge tolerance in seconds, and
   `--max-gap 1.5` to configure which gaps should be treated as unverified.

| Status | Meaning |
| --- | --- |
| `inside_word` | Timestamp strictly inside a recognized word. |
| `near_word` | Timestamp within the margin of a word edge. |
| `between_words` | Outside the margin with transcribed words on both sides within the maximum gap. |
| `unverified` | Outside covered speech or in a long gap; listen manually. |

Exit codes: **0** all points between reported words; **1** review at least
one point; **2** input error. A “between words” result is not proof of silence
or a complete sentence. Whisper can miss words, and estimated timing can drift.
This tool audits a plan, not the exported MP4. It does not repair cuts.

## License

[MIT](LICENSE).
