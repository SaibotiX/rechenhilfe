"""Helper modules of the build pipeline ``tools/build.py`` (usage: tools/README.md,
file format: docs/FILE_FORMAT.md).

common     paths, BuildError, console report, tool lookup
sources    step 1: load + lint the .bas library, consistency checks, example results
vectorrun  step 2: all vector files through the emulator's vector runner
helpgen    step 3: generated help functions ueber(), hilfe(), kapitel(n), suche(t)
catalog    step 4: build/catalog.json (metadata + example call with its emulator result)
devices    simulated handhelds (EmuMathServer with the restrictions of other devices)
selftest   step 5: device self-test set (DATA.tests), verified through the Lua app
luabuild   step 6: DATA block, mathe.lua, luac, Luna, .tns container check
e2e        step 6: end-to-end check in the PC harness (install, self-test, guided mode)
textout    step 7: dist/mathe_definitionen.txt and dist/einzeln/<name>.txt
docgen     step 8: FUNKTIONEN.md, funktionen.html, FUNKTIONEN.pdf
tnscheck   structural check of the .tns container Luna wrote (no decoding)
"""
