# Module: Audio

For game repositories that ship sound. Commands are the ai-toolkits `audio/cli.py`, checked against tag `audio-v0.1.0`; its `audio/README.md` has the options. Pin it in `Tools/.audio-toolkit/` as `modules/blender.md` "Pinned toolkit copies" says, and run every command from the game repository root. It needs `ffmpeg` and `ffprobe` on PATH.

## Make a file game-ready
- `python Tools/.audio-toolkit/audio/cli.py process <file> --profile <sfx|ui|voice|music|ambience> --out <dir>` trims, fades and normalises loudness into a new file. It never changes the original and refuses to overwrite.
- `python Tools/.audio-toolkit/audio/cli.py validate <file or dir> --profile <profile>` checks loudness, peak, duration, rate, channels, format and silence.

## Record where it came from
- `python Tools/.audio-toolkit/audio/cli.py import <file> --source <elevenlabs|recording|...> --licence "<terms>" --dest <dir> --registry assets.md` copies a file made elsewhere. It writes `<name>.provenance.json` next to it and a row in `assets.md`. An empty or unknown licence stops it.
- `python Tools/.audio-toolkit/audio/cli.py provenance <dir>` fails on any audio file without a record. Run it before review.

The toolkit never calls a generation service. Paid generation (ElevenLabs and others) follows "Paid calls and budget" in `modules/assets.md`.
