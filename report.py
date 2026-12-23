import io
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib.utils import simpleSplit

pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))


def pdf(item):
    out = io.BytesIO()
    c = canvas.Canvas(out, pagesize=(595, 842))
    c.setTitle("WhyFlow | Investigation")
    r = item["result"]

    def rect(x, y, w, h, color):
        c.setFillColor(color)
        c.roundRect(x, y, w, h, 4, fill=1, stroke=0)

    def txt(x, y, s, n=11, font="STSong-Light", color="#153147"):
        c.setFillColor(color)
        c.setFont(font, n)
        c.drawString(x, y, str(s))

    def page(i):
        c.setFillColor("#FFFFFF")
        c.rect(0, 0, 595, 842, fill=1, stroke=0)
        rect(0, 746, 595, 96, "#102B40")
        txt(38, 799, "WHYFLOW   /   INVESTIGATION", 14, "Helvetica-Bold", "#61E2CE")
        txt(
            38,
            766,
            "Delivery intelligence" if i == 1 else "Supporting evidence",
            21,
            "Helvetica-Bold",
            "#FFFFFF",
        )
        txt(
            38,
            32,
            item["date"] + "    /    " + item["source"] + "    /    " + item["mode"],
            10,
        )
        txt(510, 32, f"{i}   /   2", 10)

    def block(y, s, n=11):
        for v in simpleSplit(str(s), "STSong-Light", n, 515):
            while pdfmetrics.stringWidth(v, "STSong-Light", n) > 515:
                cut = 1
                while pdfmetrics.stringWidth(v[: cut + 1], "STSong-Light", n) < 514:
                    cut += 1
                txt(40, y, v[:cut], n)
                y -= 16
                v = v[cut:]
            txt(40, y, v, n)
            y -= 16
        return y - 4

    def heading(y, s):
        txt(40, y, s, 11, "Helvetica-Bold", "#00796E")
        return y - 21

    page(1)
    y = block(716, r["scope"])
    y = block(y, item["q"][:125], 12)
    y = heading(y - 10, "01    EXECUTIVE SUMMARY")
    for line in r["lines"]:
        y = block(y, line)
    if r["chart"] is not None:
        y = heading(y - 9, "02    DELAY RATE BY " + str(r["chart"].index.name).upper())
        for name, val in r["chart"].items():
            txt(40, y, str(name)[:11], 10)
            rect(168, y - 1, 280, 9, "#E1EFEE")
            if val > 0:
                rect(168, y - 1, 280 * val, 9, "#138B80")
            txt(466, y, f"{val:.1%}", 10)
            y -= 17
    y = heading(y - 12, "NEXT STEPS")
    for action in r["actions"]:
        y = block(y, action)
    block(
        78,
        "Group differences are investigation leads. They do not establish causation.",
        10,
    )
    c.showPage()
    page(2)
    y = heading(706, "ANALYSIS STEPS")
    y = block(y, "  /  ".join(r["trace"]))
    y = heading(y - 15, "ORDER SAMPLE   /   UP TO 15 RECORDS")
    ev = list(r["tables"].values())[-1]
    for i, row in enumerate(
        [["Order", "Warehouse", "Weather", "Process h", "Delivery h", "Late"]]
        + ev[
            [
                "order_id",
                "warehouse",
                "weather",
                "processing_hours",
                "delivery_hours",
                "delayed",
            ]
        ]
        .head(15)
        .values.tolist()
    ):
        if i % 2 == 0:
            rect(36, y - 7, 525, 23, "#E9F5F4")
        for x, v in zip([42, 145, 250, 340, 425, 510], row):
            txt(x, y, str(v)[:10], 9)
        y -= 26
    if ev.empty:
        y = block(y, "No delayed orders in this selection.")
    y = heading(y - 18, "METHOD")
    block(
        y,
        "Rates use delayed orders divided by all selected orders. A weather-adjusted gap compares both weeks using the selected week’s weather shares. Other differences may remain. Long labels are abbreviated. See the data view for full records.",
    )
    c.save()
    return out.getvalue()
