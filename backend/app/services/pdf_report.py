"""Render an offline PDF with the accepted comparison and a full day of decisions."""

from collections.abc import Sequence
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from app.api.schemas import ResolvedInputs, ResponseMetadata, Strategy, StrategyResponse

INK = colors.HexColor("#1E293B")
BRAND = colors.HexColor("#00BCD4")
PALE = colors.HexColor("#CAF0F8")
AMBER = colors.HexColor("#D18A12")
GREEN = colors.HexColor("#198451")
BLUE = colors.HexColor("#0077B6")
W, H = 595, 842
MARGIN = 38


def header(canvas: Canvas, label: str, page: int) -> None:
    canvas.setFillColor(INK)
    canvas.rect(0, H - 73, W, 73, fill=1, stroke=0)
    canvas.setFillColor(BRAND)
    canvas.rect(MARGIN, H - 49, 8, 24, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 20)
    canvas.drawString(MARGIN + 18, H - 45, "HelioMind")
    canvas.setFont("Helvetica", 10)
    canvas.drawRightString(W - MARGIN, H - 43, label)
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica", 9)
    canvas.drawString(MARGIN, 26, "Simulated, perfect-foresight weather")
    canvas.drawRightString(W - MARGIN, 26, str(page))


def paragraph(canvas: Canvas, text: str, y: float) -> float:
    style = getSampleStyleSheet()["BodyText"]
    style.textColor = INK
    item = Paragraph(escape(text), style)
    _, height = item.wrap(W - 2 * MARGIN, 700)
    item.drawOn(canvas, MARGIN, y - height)
    return y - height - 9


def chart(
    canvas: Canvas, title: str, y: float, lines: Sequence[tuple[Sequence[float], colors.Color]]
) -> None:
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawString(MARGIN, y, title)
    left, bottom, width, height = MARGIN + 31, y - 112, W - 2 * MARGIN - 31, 92
    low = min(0.0, min(min(values) for values, _ in lines))
    high = max(1.0, max(max(values) for values, _ in lines))
    canvas.setStrokeColor(PALE)
    canvas.rect(left, bottom, width, height, fill=0, stroke=1)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(MARGIN, bottom + height, f"{high:.1f}")
    canvas.drawString(MARGIN, bottom, f"{low:.1f}")
    for hour in (0, 6, 12, 18, 24):
        canvas.drawString(left + (width - 18) * hour / 24, bottom - 12, f"{hour:02}:00")
    for values, color in lines:
        path = canvas.beginPath()
        for i, value in enumerate(values):
            x = left + width * i / len(values)
            pos = bottom + height * (value - low) / (high - low)
            if i == 0:
                path.moveTo(x, pos)
            else:
                path.lineTo(x, pos)
        canvas.setStrokeColor(color)
        canvas.setLineWidth(1.4)
        canvas.drawPath(path, stroke=1)


def comparison_pdf(
    inputs: ResolvedInputs, results: dict[Strategy, StrategyResponse], provenance: ResponseMetadata
) -> bytes:
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=(W, H), pageCompression=1)
    canvas.setTitle("HelioMind | Simulated energy plan")
    canvas.setAuthor("HelioMind")
    header(canvas, "COMPARISON REPORT", 1)
    y = paragraph(canvas, inputs.scenario.name, 740)
    y = paragraph(
        canvas,
        f"{provenance.date} | {inputs.scenario.site.location.timezone} | "
        f"{provenance.mode} | {provenance.weather_source} | seed {provenance.seed}",
        y,
    )
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(MARGIN, y - 8, "Strategy")
    labels = ("Gross bill", "Inventory credit", "Adjusted cost", "Comfort", "Unmet C h")
    columns = (233, 320, 393, 462, 550)
    for x, label in zip(columns, labels, strict=True):
        canvas.drawRightString(x, y - 8, label)
    for offset, (key, result) in enumerate(results.items()):
        row = y - 28 - offset * 22
        if offset % 2 == 0:
            canvas.setFillColor(PALE)
            canvas.rect(MARGIN, row - 5, W - 2 * MARGIN, 18, fill=1, stroke=0)
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica", 9)
        label = key.replace("_", " ").title() + (" (Rules fallback)" if result.fallback else "")
        canvas.drawString(MARGIN + 3, row, label)
        comfort = (
            "N/A" if result.comfort_percentage is None else f"{result.comfort_percentage:.2f}%"
        )
        values = (
            f"{result.gross_bill:.2f}",
            f"{result.inventory_credit:.2f}",
            f"{result.adjusted_cost:.2f}",
            comfort,
            f"{result.unmet_degree_hours:.2f}",
        )
        for x, value in zip(columns, values, strict=True):
            canvas.drawRightString(x, row, value)
    y = (
        paragraph(
            canvas,
            f"Bill figures in {inputs.scenario.site.tariff.currency}. "
            "Inventory credit estimates stored energy value.",
            y - 120,
        )
        - 8
    )
    optimizer = results["optimizer"]
    intervals = optimizer.plan.intervals
    chart(
        canvas,
        "Optimizer power (kW): solar (amber), battery discharge (green), grid (blue)",
        y,
        (
            ([r.solar_potential_kw for r in intervals], AMBER),
            ([r.battery_discharge_kw for r in intervals], GREEN),
            ([r.grid_import_kw for r in intervals], BLUE),
        ),
    )
    chart(
        canvas,
        "Battery charge (%) - zero line denotes no storage when absent",
        y - 142,
        (([r.battery_soc_percent or 0 for r in intervals], GREEN),),
    )
    paragraph(
        canvas,
        f"Optimizer dispatch: {optimizer.metadata.actual_strategy or 'optimizer'}. "
        "Each row in the plan uses the same 15-minute timebase.",
        y - 286,
    )
    canvas.showPage()
    for page in range(2):
        header(canvas, "OPTIMIZER PLAN | 24 HOURS", page + 2)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(
            MARGIN,
            746,
            "Local time     Solar kW     Load kW     Grid kW     SOC %     Primary decision",
        )
        for index, item in enumerate(intervals[page * 48 : (page + 1) * 48]):
            row = 730 - index * 13
            if index % 2 == 0:
                canvas.setFillColor(PALE)
                canvas.rect(MARGIN, row - 3, W - 2 * MARGIN, 12, fill=1, stroke=0)
            canvas.setFillColor(INK)
            canvas.setFont("Helvetica", 8.5)
            soc = "N/A" if item.battery_soc_percent is None else f"{item.battery_soc_percent:.1f}"
            canvas.drawString(MARGIN + 2, row, item.starts_at.strftime("%H:%M"))
            for x, value in zip(
                (135, 190, 244, 292),
                (
                    f"{item.solar_potential_kw:.2f}",
                    f"{item.served_load_kw:.2f}",
                    f"{item.grid_import_kw:.2f}",
                    soc,
                ),
                strict=True,
            ):
                canvas.drawRightString(x, row, value)
            canvas.drawString(307, row, item.reason_code)
        canvas.showPage()
    header(canvas, "ASSUMPTIONS & PROVENANCE", 4)
    y = 742
    for line in (
        f"Assumptions version {provenance.assumptions_version}. "
        f"Input hash {provenance.input_hash}.",
        "Synthetic weather is scenario data. Forecast weather may differ from actual conditions.",
        "Zones use a one-node resistance-capacitance thermal model with fixed equipment COP.",
        "Every strategy uses the same deterministic appliance schedule. The LP chooses cooling and "
        "energy flows around those appliance start times.",
        "Gross bill uses the entered tariff and pro-rated monthly demand charge. Adjusted cost "
        "deducts separately estimated end-of-day battery inventory credit.",
        "The optimizer runs HiGHS and undergoes full simulation replay. A failed or rejected "
        "solve returns a labelled Rules fallback.",
        "Comfort is soft for occupied intervals. Critical loads and physical equipment limits "
        "are hard constraints. See the exported CSV for each interval's detailed explanation.",
        "Full specification: docs/ASSUMPTIONS.md in the HelioMind repository.",
    ):
        y = paragraph(canvas, line, y)
    canvas.save()
    return buffer.getvalue()
