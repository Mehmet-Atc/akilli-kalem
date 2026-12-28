# Smart Pen (Akıllı Kalem)

Writing with a mouse is hard. Smart Pen is an on-screen pen for Windows that understands your shaky mouse writing
and replaces it with neat handwriting that looks the same every time. It works on top of any program, and it works offline.

The menus and the recognition are available in **English** and **Turkish**.

## Getting started (nothing to install)
1. Download **AkilliKalem-Windows.zip** from the [latest release](https://github.com/Mehmet-Atc/akilli-kalem/releases/latest).
2. Extract it (right-click → *Extract All*). Do not run it from inside the zip.
3. Double-click **`AkilliKalem.cmd`**. The toolbar opens on the right side of the screen.
4. Optional: double-click `Masaustune-kisayol.cmd` to put a shortcut on the desktop.

The ready-to-run zip contains its own copy of Python 3.12 (with tkinter and numpy), so you do not need to install anything.
Windows 10 or 11 is needed.

**With your own Python instead:** download the code (**Code → Download ZIP**), install
[Python 3.12 or newer](https://www.python.org/downloads/) (recommended: `pip install numpy`) and double-click `AkilliKalem.pyw`.

When a new version comes out, a small green note appears under the toolbar title; click it to open the download page.
The program checks the version number on GitHub at most once a day and sends nothing about you; you can turn this off in the settings.

The program starts in Turkish on a Turkish Windows and in English everywhere else.
You can change the menu language and the writing language separately in the settings (gear button).

## Writing
1. With **Smart write** selected, write anywhere on the screen and pause for 0.8 seconds. Your writing becomes neat.
2. Keep writing right next to it and the letters join the same word. Leave a little space to start a new word.
3. If something was misread, click the right suggestion below it, or **right-click** the text later and type the correction.
   The program learns from every correction.

## Better accuracy (recommended)
Gear button → **Practice**. Write the requested characters with your own mouse. **Three rounds** are recommended.
The program learns how you write and shows your real accuracy.

- Print the letters separately. Joined-up (cursive) writing is not read well.
- If you only write numbers, choose **Numbers and math** in the settings.

## Math
Smart Pen reads math as well: digits, `+ − × ÷ = ( ) / % , .`, the symbols `< > ≠ ≤ ≥ ± √ π ° ∞ ≈`, and powers. Letters next to numbers are treated as variables (`2x+3=7`), and an expression written with gaps
(`3 + 5 = 8`) is read as a whole. If you only write math, choose **Numbers and math** in the settings.

**Powers:** write the exponent small and raised, right after the base: `x²`, `2⁵`, `10⁴`, `aⁿ`.
You can also add it later, after the base has already turned into neat text.

**Subscripts:** after a short pause, write a small digit (or n, i, x, k, m, a, t) lowered, right after the text: `x₁`, `aₙ`, `H₂`.

**Fractions:** write the numerator, draw a flat line under it, then write the denominator under the line.
You can write it all in one go, or pause between the parts; the numerator and denominator are centred over a neat bar.
A line drawn under text after a pause first looks like an underline, and becomes a fraction when you write under it.
Signs made of lines over each other (`= ≤ ≥ ± ÷`) and letters with flat strokes (`E T F Z 2 5 7`) are not taken for fractions.

**Roots:** draw the root sign with a long bar on top and write the expression under the bar: `√25`, `√x`, `√(x+1)`, `2√9`.
The bar of a neat root always covers what is under it.

## Choosing what to practise
In the Practice window, **Choose what to practise…** lets you pick groups (small letters, capitals, digits,
math symbols, the characters that were misread before) or single characters. The choice is remembered.

## Tools
| Tool | What it does |
|---|---|
| Mouse (Esc) | Use the programs underneath while your writing stays on the screen |
| Pen, Highlighter | Freehand drawing without conversion |
| Shape | Line, arrow, rectangle, ellipse, triangle (Shift: perfect proportions) |
| Eraser | Erases **whole items** or **only the part you touch**, with adjustable size (slider or mouse wheel) |
| Move | Drag items; on text the mouse wheel changes the size. Drag an empty place to move the page |
| Laser | A red dot to point at things. Hold the button and draw: the trace fades away by itself and leaves nothing on the page |
| Small buttons | Undo (Ctrl+Z), redo (Ctrl+Y), whiteboard / blackboard, clear, file, curtain, settings |

Ctrl+Alt+K switches between pen and mouse from anywhere.

### Saving, pages and zoom
- **File** button: new work, open (Ctrl+O), save (Ctrl+S), save as, **save as PDF** (one page per page), save the screen as a picture.
  Work is saved as an `.akalem` file with every page; opened text can still be continued and corrected.
  Closing the program with unsaved work asks whether to save it first.
- **Pages:** the arrows under the buttons go to the previous and next page (Page Up / Page Down). Click the page number to add a new page or delete one.
  Each page keeps its own background, zoom and undo history.
- **Zoom:** Ctrl + mouse wheel zooms where the mouse is; the magnifier buttons and Ctrl + / Ctrl − also zoom, and the percentage (or Ctrl+0)
  goes back to actual size. Writing while zoomed in gives smaller, finer text; the pen looks equally thick at any zoom.
- **Curtain** (eye button): covers the screen. Drag the bar at its bottom to show the screen bit by bit; ✕ or the button again removes it.

## How accurate is it?
Measured on computer-generated mouse-like writing in four handwriting styles the test model had never seen, with a known line height.
"Shape" counts characters that look the same (O/0, C/c) as one.

| Situation | Letter shape read correctly |
|---|---|
| Careful writing, nothing taught | 93–99% |
| Careful writing, 6 samples per letter taught | 98–99.9% |
| Messy writing, 6 samples per letter taught | 95–98% |

When look-alikes are counted separately, the second row becomes 90–95%.

Whole math expressions read without a single mistake, same test set-up (Smart write mode, close and spaced writing):

| Situation | Before this update | Now |
|---|---|---|
| Hand-made shapes, nothing taught | 66% | 92% |
| Unseen styles, nothing taught | 35–63% | 60–84% |
| Unseen styles, 3 samples of each digit and symbol taught | 36–63% | 79–92% |

These are synthetic results; the Practice window shows the accuracy for your own hand.

## Good to know
- A lone O and 0, or I and l, have the same shape. The program decides by size and neighbouring letters.
- It works on the primary screen only.
- Personal records stay in the `data` folder on your computer. Delete `data/ogrenilenler.json` to reset what was learned.
- If Windows has a handwriting recognizer for your writing language, it is used as a second opinion for words.

## How it works
Strokes are split into letters and classified by a small neural network that ignores stroke order and direction.
Letter size, the baseline and a small language model choose between look-alikes. Your own samples fine-tune the last layer.

## Development
Comments are in English; most names in the code are Turkish.

- `python test/olcum.py model/sakli.bin` measures accuracy on unseen handwriting styles.
- `python test/uygulama_testi.py <folder>` and `python test/gercek_fare_testi.py <picture.png>` test the application.
- `python test/yeni_ozellikler_testi.py <folder>` tests zoom, pages, saving, PDF, laser, curtain and the update note.
- `python test/yapilar_testi.py <folder> [rounds]` measures fractions, roots and subscripts; `python test/yapilar_karsilastirma.py` checks that they do not change ordinary writing.
- `python egitim/egit.py model/harfler.bin 560` trains the model again (needs numpy and pygame).
- `python paketle.py` creates the zips for sharing in `dist/`: the program only, and the ready-to-run one with Python inside (run it with a Windows Python 3.12 that has numpy).

## License and credit
Copyright 2026 Mehmet Atıcı. All rights reserved.

Smart Pen is free to use, and you may share complete, unmodified copies free of charge. Wherever you publish, offer or present it, you must name **Mehmet Atıcı** as the developer and keep the license. Copies must also link to this page. Modified versions may not be published without permission. The full terms are in [LICENSE](LICENSE).

The program runs on software made by others (Python, numpy, Windows components), which is covered by its own licenses.
The ready-to-run zip includes Python 3.12 and numpy unchanged; their licenses are in `python/LICENSE.txt` and in the numpy folder.
