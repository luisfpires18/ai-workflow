# Kit: game

Rules for the builder in this project, on top of `builder.md`.

- Automated runs are silent. Unity: in batch mode set `AudioListener.volume = 0f`
  at the start of every test or `-executeMethod` entry point
  (`if (Application.isBatchMode) AudioListener.volume = 0f;`). Godot: `--headless`.
- If a step needs the engine editor closed, close only the editor that has this
  project open (match its project path in the process command line). Never close
  other editors and never kill by process name.
- 3D work goes through Blender: headless scripts with `bash scripts/blender.sh
  [file.blend] <script.py>`. Commit the script, not only its output.
- Evidence is batch-mode test results and screenshots or renders saved in
  `<job folder>/round-<N>/evidence/`, listed in build.md next to the criterion each proves.
- One job runs at a time in this project: the editor and engine caches are shared.
