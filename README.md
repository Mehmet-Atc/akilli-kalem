# Smart Pen (Akıllı Kalem)

Writing with a mouse is hard. Smart Pen is an on-screen pen for Windows that understands your shaky mouse writing
and replaces it with neat handwriting that looks the same every time. It works on top of any program, and it works offline.

The menus and the recognition are available in **English** and **Turkish**.

## Requirements
- Windows 10 or 11
- [Python 3.12 or newer](https://www.python.org/downloads/)
- Recommended: `pip install numpy` (faster, and learns your writing better; the program also runs without it)

## Getting started
Download the code (**Code → Download ZIP**), extract it and double-click `AkilliKalem.pyw`.
The toolbar opens on the right side of the screen.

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
| Move | Drag items; on text the mouse wheel changes the size |
| Small buttons | Undo (Ctrl+Z), redo (Ctrl+Y), whiteboard / blackboard, clear, save picture, settings |

Ctrl+Alt+K switches between pen and mouse from anywhere.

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
- `python egitim/egit.py model/harfler.bin 560` trains the model again (needs numpy and pygame).
- `python paketle.py` creates the zip for sharing in `dist/`.

## License and credit
Copyright 2026 Mehmet Atıcı. All rights reserved.

Smart Pen is free to use, and you may share complete, unmodified copies free of charge. Wherever you publish, offer or present it, you must name **Mehmet Atıcı** as the developer and keep the license. Copies must also link to this page. Modified versions may not be published without permission. The full terms are in [LICENSE](LICENSE).

The program runs on software made by others (Python, numpy, Windows components), which is covered by its own licenses.
