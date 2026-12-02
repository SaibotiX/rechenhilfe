# Reference Guide examples used by test_emulator.py

* `builtins_a.json` – research sheet of the built-ins: accepted forms, argument counts, printed page
  of the device's reference guide (EN, current edition) and the guide's worked examples.
  The examples are screenshots in the guide; they were transcribed by hand into Basic text
  (`"in"` → `"out"`, with the mode noted in the guide).
* `expected_skips.json` – every example that is not compared, with the reason:
  `refuse: …` (the emulator must raise NotEmulated/NotWhitelisted – this is asserted),
  `skip: …` (multi-step examples that use Ans or the transcription's `->` notation, truncated
  screenshots, commands answering "Done"), `differs: …` (known difference of form).
  Regenerate only deliberately; a new entry means a new documented limitation.
