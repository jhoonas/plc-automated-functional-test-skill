"""Draw the invented HMI screens used by the tank-fill example (no real system involved).

usage: python make_example_images.py
Writes img/C1_alarm.png, img/E1_watchdog.png, img/B1_running.png, and two overlapping tiles
tiles/left.png + tiles/right.png of B1_running, to try stitch_tiles.py on.
"""
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 900


def font(size, bold=False):
    names = (["arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else []) + ["arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def screen(step, step_colour, alarm, page_lines, buttons):
    im = Image.new("RGB", (W, H), "#C8CDD2")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 70), fill="#E9ECEF")
    d.text((20, 20), "DEMO PLANT", font=font(26, True), fill="#20262C")
    d.rectangle((300, 10, W - 220, 60), fill="#C0392B" if alarm else "#FFFFFF", outline="#20262C")
    d.text((310, 22), alarm or "", font=font(20), fill="#FFFFFF" if alarm else "#20262C")
    d.text((W - 200, 22), "2026-01-15 10:42", font=font(18), fill="#20262C")
    d.rectangle((0, 90, W - 220, 420), fill="#DDE1E5", outline="#9AA1A8")
    d.rectangle((560, 140, 760, 380), outline="#20262C", width=3)
    d.text((600, 390), "TANK 1", font=font(18, True), fill="#20262C")
    d.line((80, 400, 1360, 110), fill="#3D5A80", width=3)          # a trend line across the middle
    d.rectangle((430, 150, 520, 180), fill="#2E8B57" if "Filling" in step else "#9AA1A8")
    d.text((440, 154), "XV-101", font=font(16), fill="#FFFFFF")
    d.rectangle((0, 440, W - 220, 490), fill=step_colour)
    d.text((14, 452), "Current step: " + step, font=font(22, True), fill="#FFFFFF")
    y = 530
    for line in page_lines:
        d.text((60, y), line, font=font(22), fill="#20262C")
        y += 40
    x = 60
    for b in buttons:
        d.rounded_rectangle((x, 780, x + 420, 840), radius=8, fill="#6C8EBF", outline="#3D5A80", width=2)
        d.text((x + 30, 796), b, font=font(22, True), fill="#FFFFFF")
        x += 460
    d.rectangle((W - 210, 90, W - 10, H - 20), fill="#E9ECEF", outline="#9AA1A8")
    for i, name in enumerate(["Overview", "Tank 1", "Alarms", "Settings"]):
        d.rectangle((W - 200, 100 + i * 70, W - 20, 160 + i * 70), fill="#F8F9FA", outline="#9AA1A8")
        d.text((W - 190, 118 + i * 70), name, font=font(20), fill="#20262C")
    return im


def main():
    os.makedirs("img", exist_ok=True)
    os.makedirs("tiles", exist_ok=True)
    c1 = screen("2.0 Open inlet valve", "#C0392B",
                "TANK 1 | XV-101 inlet valve not open | step 2.0 Open inlet valve",
                ["Opening the inlet valve.", "The inlet valve did not report open within 5 s."],
                ["Retry", "Stop"])
    c1.save("img/C1_alarm.png")
    e1 = screen("Paused", "#C0392B",
                "TANK 1 | filling took longer than 3 min | step 3.0 Filling",
                ["Paused in step 3.0 Filling.", "Remove the cause, then press Resume."],
                ["Resume"])
    e1.save("img/E1_watchdog.png")
    b1 = screen("3.0 Filling", "#1F4E79", "",
                ["Level 62.4 %", "Target 80.0 %", "Time in step 00:01:12"], ["Stop"])
    b1.save("img/B1_running.png")
    overlap = 12
    b1.crop((0, 0, W // 2 + overlap, H)).save("tiles/left.png")
    b1.crop((W // 2, 0, W, H)).save("tiles/right.png")
    print("wrote img/C1_alarm.png img/E1_watchdog.png img/B1_running.png tiles/left.png tiles/right.png")


if __name__ == "__main__":
    main()
