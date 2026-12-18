# trail
Open a log file and trail follows it as it grows, painting the lines you care about in colour so errors stand out from the noise.

## Chapter 1: Running it

```
python3 app.py
```

If you downloaded a release, the equivalent is `python3 trail.pyz` with the file `trail.pyz` from the Releases page.

Python 3.8+ and Tk are all you need. When Tk is missing on Debian or Ubuntu, `sudo apt install python3-tk` provides it. No packages from PyPI are involved.

## Chapter 2: Following a file

Press Open and choose a text file, or pick one of your ten most recent files from the drop-down beside the button. trail shows the last 64 KB straight away, so you start with some context, and then checks the file twice a second. Anything appended appears at the bottom.

If the view is already scrolled to the bottom, it keeps scrolling as lines arrive. Scroll up and it stays put, so you can read an older stretch without being yanked away. Scroll back to the bottom to resume following.

The in-memory buffer holds the most recent 5,000 lines. Older ones fall off the top of the view, though the file on disk is of course untouched.

### When the file is truncated or rotated

If the file becomes smaller than the position trail had reached, it assumes the log was rotated or emptied, and starts again from the beginning of the new content. Lines that were only half written when trail looked are held back until their newline arrives, so you never see a broken line.

## Chapter 3: Highlighting

Highlights are case-insensitive regular expressions, each tied to a colour. Type an expression in the Highlight regex box, choose a colour (red, orange, green, blue, purple or brown), and press Add. Lines are coloured immediately, including those already on screen.

The order matters: when several expressions match a line, the first one added wins. Two are provided at first:

| Expression | Colour |
|------------|--------|
| `error\|fatal\|exception` | red |
| `warn` | orange |

The current list is printed next to the Add button. Clicking that text removes the most recently added highlight. An invalid expression is refused with a message in the status line.

Some expressions worth keeping:

- `\b5\d\d\b` for HTTP server errors in an access log
- `timeout|refused` for connection trouble
- `^\s+at ` for the lines of a stack trace
- `deploy(ed|ing)` to mark release activity

## Chapter 4: Pause and filter

Tick Pause, or press Ctrl+P, to freeze the display. trail stops reading while paused, and when you resume it catches up on everything written in the meantime, so nothing is lost.

The Filter box narrows the view to lines containing your text, ignoring case. The filter is plain text, not a regular expression. It applies to what is on screen and to new lines. Clear the box to see everything again. Clear view empties the display and the buffer, but it does not touch the file.

## Chapter 5: Keys

| Keys | Action |
|------|--------|
| Ctrl+O | Open a file |
| Ctrl+P | Pause or resume |
| Ctrl+F | Jump to the Filter box |

## A sample session

You are debugging a flaky web service. Open its log, add a highlight for `timeout` in purple, and leave the red and orange defaults alone. Reproduce the problem in your browser. As requests come in, normal lines stay plain, warnings turn orange, and the purple timeouts line up in a column you can see at a glance. Tick Pause when the interesting stretch scrolls past, read it calmly, then untick to catch up. Type the request id into Filter to see only the lines that belong to one request. When the bug is fixed, remove the temporary highlight by clicking the list next to Add.

## Chapter 6: What is saved

trail remembers your recent files and your highlight list when the window closes.

- Linux and macOS: `~/.config/trail/state.json`
- Windows: `%APPDATA%\trail\state.json`

It does not store log contents. It also does not reopen a file at launch, so starting the program never reads anything until you choose a file.

## Chapter 7: Limits

- Polling, not file-system events. Up to half a second of delay is normal, and a very busy log can be several hundred lines behind at times, but nothing is dropped.
- Text files only. Compressed logs such as `.gz` have to be unpacked first.
- Bytes that are not valid UTF-8 are replaced with a placeholder character.
- Highlight colours are the basic Tk colour names. There is no custom colour picker.
- A filter hides lines but does not remove them from the buffer, so removing the filter brings them back, up to the 5,000-line cap.
- Very long single lines make the horizontal scroll awkward since wrapping is off.
- Following a file on a slow network share works but feels sluggish.

## Chapter 8: Questions

**Can I follow several files at once?** Not in one window. Start a second copy of the program for another file.

**Why does it skip the first line of a big file?** When a file is larger than 64 KB, trail starts reading in the middle. The first fragment is likely a partial line, so it is discarded.

**Do highlights apply to the filter?** No, they are independent. A line can be both filtered in and coloured.

## Chapter 9: Ahead

- Several tabs, one per file.
- A save-view-to-file command.
- Filter by regular expression.
- Custom colours.

## Licence

MIT.
