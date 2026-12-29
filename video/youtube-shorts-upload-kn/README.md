# YouTube Shorts upload guide (Kannada), 1080x1920, 30 fps

- `data.js`: Kannada captions with word timings, and the Lucide icons used (ISC licence)
- `scene.js`: all animation. Each entrance also registers its own sound, so picture and SFX share one clock
- `render.js`: draws the frames (`node render.js video`, or `node render.js stills 1.5 20` to preview)
- `mix.py`: SFX, music ducking and loudness. Sounds come from `sfx-library/sounds.json`

Needs Node with Playwright, FFmpeg, Python with numpy, and the `fonts-noto-core` fonts.

    node render.js video
    python3 mix.py voice.wav build ../../output.mp4
