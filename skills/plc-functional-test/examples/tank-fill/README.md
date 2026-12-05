# Example: tank-fill (invented)

A made-up fill sequence with four cases, showing the report pipeline end to end without any PLC. The images are drawn by `make_example_images.py`; nothing here comes from a real plant.

Run it from this folder (Python 3 with Pillow and NumPy; Node.js; `npm install docx@9` done once in this folder):

```
python make_example_images.py
python ../../scripts/stitch_tiles.py img/B1_stitched.png tiles/left.png tiles/right.png
python ../../scripts/draw_boxes.py
python ../../scripts/contact_sheet.py sheet.png B1_running C1_alarm E1_watchdog
python ../../scripts/build_report_data.py
node   ../../scripts/make_report.js "Tank 1 functional test (example).docx" --pdf
```

Then try the text width check on the alarm texts. The example screens use Arial (or DejaVu Sans) at 20 px, and the alarm line shows about 1060 px:

```
python ../../scripts/text_width.py measure img/C1_alarm.png --band 14 56 --x0 305 --x1 1378 --light-text
python ../../scripts/text_width.py check alarm_texts.txt --font arial.ttf --size 20 --limit 1060
```
