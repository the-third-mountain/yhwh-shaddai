# Shaddai · שדי

Shaddai uses the graphical YHWH layout in a terminal, with Files, a built-in
editor, shell tabs, and an Inbox. It keeps the Wadi el-Hol backdrop in Genesis.
The optional [Baal](https://github.com/the-third-mountain/yhwh-baal)
interface uses the same runtime with the framed layout and navigation grid.

```sh
pip install yhwh-shaddai
yhwh-shaddai --help
yhwh-shaddai --snapshot 112x32
yhwh shaddai ~/Documents
```

The first workspace launch builds its C runtime using GNU Make and a C
compiler. Bash supplies the prefix and shell configuration. FreeType headers
enable antialiased text and pixel previews. On a numbered Linux console,
the graphics build uses DRM/KMS when available. GPM supplies console mouse
input. Use `--text` for character cells. FFmpeg and mpv provide video
and recording, yt-dlp provides online songs, and Poppler provides PDF previews.

Run `make check` to build and test both terminal layouts. `make install` and
`make develop` honor `PREFIX`, which defaults to `~/.global`. See the
[workspace guide](doc/tty.md) and [keyboard reference](doc/keys.md).

The terminal workspace and its resources come from
[the YHWH monorepo](https://github.com/yhwhs-sacred-landfill/yhwh-monolith/tree/e1df310/lib/shdi).
Bundled fonts retain their original license files.
