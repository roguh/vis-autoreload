# vis-autoreload

Reloads the focused file in [vis](https://github.com/martanne/vis) when something else changes it on disk.

## Install

Put this folder at `~/.config/vis/vis-autoreload`, or symlink it:

```sh
ln -s ~/src/vis-autoreload ~/.config/vis/vis-autoreload
```

Then add this to `visrc.lua`, after `require('vis')`:

```lua
require('vis-autoreload/init')
```

It need vis version >= 0.8 with `vis:communicate`. Tested on v0.9.

## Try it

```sh
echo one > /tmp/junk.txt
vis /tmp/junk.txt
```

In another terminal:

```sh
echo two >> /tmp/junk.txt
```

In 2 seconds, `two` shows up in vis.

## Limits

- A reload loses undo history.
- Files over 1MB are skipped. The limit and the 2 second interval are in `init.lua`.
- Unsaved edits are never replaced. Use `:e!` to take the disk copy or `:w!` to keep yours.
- A file open in two splits won't reload. Vis refuses and repeats its message until you close one.
- Only the focused window is checked. Others catch up when you focus them.

## Test

```sh
python3 test_autoreload.py
```

This drives a real vis in a `pty` with a throwaway config, and takes about 10 seconds. It needs Python 3 and `ps`. Set `VIS=/path/to/vis` to test another build.

## Credits

Written by roguh and Claude (Opus 5.6, in Claude Code).
