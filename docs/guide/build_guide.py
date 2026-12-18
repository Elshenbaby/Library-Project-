"""Build docs/guide/LMS_Technical_Guide.pdf.

Run from the project root:  .venv/bin/python docs/guide/build_guide.py
Requires reportlab (documentation tool only; not an app dependency).
Code excerpts are read from the source files at build time so the guide stays accurate.
"""

from __future__ import annotations

import ast
import datetime as dt
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "guide" / "LMS_Technical_Guide.pdf"
IMAGES = ROOT / "docs" / "guide" / "images"

INK = colors.HexColor("#1c1b19")
MUTED = colors.HexColor("#5c5a55")
ACCENT = colors.HexColor("#2f5d50")
PEACH = colors.HexColor("#f0b27a")
PAPER = colors.HexColor("#f6f4ef")
CODE_BG = colors.HexColor("#f3f1ec")
LINE = colors.HexColor("#d9d4cb")

# ---------------------------------------------------------------- styles

base = getSampleStyleSheet()
S = {
    "body": ParagraphStyle("body", parent=base["BodyText"], fontName="Helvetica", fontSize=10,
                           leading=14.5, textColor=INK, spaceAfter=6),
    "small": ParagraphStyle("small", parent=base["BodyText"], fontName="Helvetica", fontSize=8.5,
                            leading=11.5, textColor=MUTED),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8.5, leading=11, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=INK),
    "cellcode": ParagraphStyle("cellcode", fontName="Courier", fontSize=7.8, leading=10, textColor=INK),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=INK,
                         spaceBefore=4, spaceAfter=10),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13.5, leading=17, textColor=ACCENT,
                         spaceBefore=12, spaceAfter=6, keepWithNext=1),
    "h3": ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=INK,
                         spaceBefore=8, spaceAfter=4, keepWithNext=1),
    "bullet": ParagraphStyle("bullet", parent=base["BodyText"], fontName="Helvetica", fontSize=10,
                             leading=14, leftIndent=14, bulletIndent=4, textColor=INK, spaceAfter=2),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=7.6, leading=9.6, textColor=INK),
    "caption": ParagraphStyle("caption", fontName="Helvetica-Oblique", fontSize=8.5, leading=11,
                              textColor=MUTED, alignment=TA_CENTER, spaceBefore=3, spaceAfter=10),
    "note": ParagraphStyle("note", fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=INK),
}

story: list = []


def P(text: str, style: str = "body"):
    story.append(Paragraph(text, S[style]))


def H1(text: str):
    story.append(PageBreak())
    story.append(Paragraph(text, S["h1"]))


def H2(text: str):
    story.append(CondPageBreak(4 * cm))
    story.append(Paragraph(text, S["h2"]))


def H3(text: str):
    story.append(CondPageBreak(3 * cm))
    story.append(Paragraph(text, S["h3"]))


def bullets(items: list[str]):
    for item in items:
        story.append(Paragraph(item, S["bullet"], bulletText="•"))
    story.append(Spacer(1, 4))


def numbered(items: list[str]):
    for i, item in enumerate(items, 1):
        story.append(Paragraph(item, S["bullet"], bulletText=f"{i}."))
    story.append(Spacer(1, 4))


COURIER_SAFE = str.maketrans({"−": "-", "→": "->", "≥": ">=", "≤": "<=", "├": "+", "└": "`", "│": "|",
                               "─": "-", "Σ": "SUM"})


def code_block(text: str, title: str | None = None):
    text = text.rstrip("\n").translate(COURIER_SAFE)
    lines = text.split("\n")
    chunks = [lines[i:i + 48] for i in range(0, len(lines), 48)]
    heading = []
    if story and isinstance(story[-1], Paragraph) and story[-1].style.name in ("h2", "h3"):
        heading = [story.pop()]
    for n, chunk in enumerate(chunks):
        pre = Preformatted("\n".join(chunk), S["code"])
        rows = [[pre]]
        if title and n == 0:
            rows.insert(0, [Paragraph(escape(title), S["small"])])
        t = Table(rows, colWidths=[16.4 * cm])
        style = [
            ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
            ("BOX", (0, 0), (-1, -1), 0.4, LINE),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
        if title and n == 0:
            style.append(("LINEBELOW", (0, 0), (-1, 0), 0.4, LINE))
        t.setStyle(TableStyle(style))
        story.append(KeepTogether((heading if n == 0 else []) + [t]))
    story.append(Spacer(1, 8))


def table(header: list[str], rows: list[list[str]], widths: list[float], code_cols: tuple = ()):
    data = [[Paragraph(h, S["cellb"]) for h in header]]
    for row in rows:
        data.append([
            Paragraph(cell, S["cellcode"] if i in code_cols else S["cell"]) for i, cell in enumerate(row)
        ])
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PAPER),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, INK),
        ("LINEBELOW", (0, 1), (-1, -1), 0.3, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t)
    story.append(Spacer(1, 10))


def note(text: str):
    t = Table([[Paragraph(text, S["note"])]], colWidths=[16.4 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fbf3e8")),
        ("LINEBEFORE", (0, 0), (0, -1), 3, PEACH),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 8))


def image(name: str, caption: str, width_cm: float = 14):
    path = IMAGES / name
    if not path.exists():
        return
    img = Image(str(path))
    ratio = img.imageHeight / img.imageWidth
    img.drawWidth = width_cm * cm
    img.drawHeight = width_cm * cm * ratio
    if img.drawHeight > 15 * cm:
        img.drawHeight = 15 * cm
        img.drawWidth = 15 * cm / ratio
    story.append(KeepTogether([img, Paragraph(caption, S["caption"])]))


def read(rel: str) -> str:
    return (ROOT / rel).read_text()


def snippet(rel: str, name: str) -> str:
    """Source of a top-level function or class (with decorators) from a project file."""
    source = read(rel)
    tree = ast.parse(source)
    lines = source.splitlines()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and node.name == name:
            start = min([d.lineno for d in node.decorator_list] + [node.lineno]) - 1
            return "\n".join(lines[start:node.end_lineno])
    raise KeyError(f"{name} not found in {rel}")


def code(rel: str, name: str | None = None):
    text = snippet(rel, name) if name else read(rel)
    code_block(text, f"{rel}" + (f"  —  {name}" if name else ""))


# ---------------------------------------------------------------- diagrams

def box(d, x, y, w, h, title, lines=(), fill=PAPER, title_fill=ACCENT):
    d.add(Rect(x, y, w, h, fillColor=fill, strokeColor=INK, strokeWidth=0.6))
    d.add(Rect(x, y + h - 14, w, 14, fillColor=title_fill, strokeColor=INK, strokeWidth=0.6))
    d.add(String(x + 4, y + h - 10.5, title, fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.white))
    for i, line in enumerate(lines):
        d.add(String(x + 4, y + h - 24 - i * 9, line, fontName="Helvetica", fontSize=6.6, fillColor=INK))


def arrow(d, x1, y1, x2, y2, label=None):
    d.add(Line(x1, y1, x2, y2, strokeColor=MUTED, strokeWidth=0.7))
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    s = 4.5
    d.add(Polygon([x2, y2, x2 - s * math.cos(ang - 0.4), y2 - s * math.sin(ang - 0.4),
                   x2 - s * math.cos(ang + 0.4), y2 - s * math.sin(ang + 0.4)],
                  fillColor=MUTED, strokeColor=MUTED))
    if label:
        d.add(String((x1 + x2) / 2 + 3, (y1 + y2) / 2 + 2, label, fontName="Helvetica", fontSize=6,
                     fillColor=MUTED))


def layers_diagram():
    d = Drawing(16 * cm, 9.2 * cm)
    w, h, x = 12.5 * cm, 1.25 * cm, 1.75 * cm
    layers = [
        ("Browser", "HTML pages, forms, links (Bootstrap + base.css)", colors.HexColor("#eeeae2")),
        ("Presentation — templates/", "Django templates, includes, template filters, context processor", PAPER),
        ("Controller — views.py + urls.py", "Receive HTTP request, check role, call forms + services, render", PAPER),
        ("Validation — forms.py", "Field formats, required fields, uniqueness pre-checks", PAPER),
        ("Business logic — services.py", "Business rules (BR-xx), DB transactions, row locks", colors.HexColor("#fbf3e8")),
        ("Data access — selectors.py + models.py", "ORM queries, derived quantities, constraints", PAPER),
        ("Database — SQLite / PostgreSQL", "9 LMS tables + Django auth/session tables", colors.HexColor("#eeeae2")),
    ]
    for i, (title, desc, fill) in enumerate(layers):
        y = d.height - (i + 1) * (h + 0.05 * cm)
        d.add(Rect(x, y, w, h, fillColor=fill, strokeColor=INK, strokeWidth=0.6))
        d.add(String(x + 8, y + h - 14, title, fontName="Helvetica-Bold", fontSize=8.5, fillColor=INK))
        d.add(String(x + 8, y + 7, desc, fontName="Helvetica", fontSize=7.2, fillColor=MUTED))
    d.add(String(0.2 * cm, d.height / 2, "request", fontName="Helvetica", fontSize=7, fillColor=MUTED))
    arrow(d, 1.2 * cm, d.height - 0.5 * cm, 1.2 * cm, 0.4 * cm)
    arrow(d, 14.6 * cm, 0.4 * cm, 14.6 * cm, d.height - 0.5 * cm)
    d.add(String(14.75 * cm, d.height / 2, "response", fontName="Helvetica", fontSize=7, fillColor=MUTED))
    return d


def er_diagram():
    d = Drawing(16.4 * cm, 13.4 * cm)
    W, H = 4.6 * cm, 2.55 * cm
    pos = {
        "user_accounts": (0.2, 10.0), "librarians": (5.9, 10.0), "members": (0.2, 6.6),
        "membership_requests": (5.9, 6.6), "books": (11.6, 6.6),
        "borrowing_transactions": (0.2, 3.2), "borrowing_items": (11.6, 3.2),
        "return_transactions": (0.2, -0.2), "return_items": (11.6, -0.2),
    }
    fields = {
        "user_accounts": ["id PK", "username UNIQUE", "password (hash)", "role MEMBER|LIBRARIAN",
                          "is_active, created_at"],
        "librarians": ["id PK", "user_account_id FK UNIQUE", "name"],
        "members": ["id PK", "user_account_id FK UNIQUE", "name, phone", "email UNIQUE",
                    "status ACTIVE|INACTIVE", "membership_date"],
        "membership_requests": ["id PK", "name, email, phone", "status PENDING|APPROVED|REJ.",
                                "submitted_at, reviewed_at", "reviewed_by FK librarians", "member_id FK UNIQUE"],
        "books": ["id PK", "title, author, category", "isbn UNIQUE NULL", "total_quantity >= 0"],
        "borrowing_transactions": ["id PK", "member_id FK", "processed_by FK librarians",
                                   "borrowing_date, due_date", "status ACTIVE|PARTIALLY_|RET."],
        "borrowing_items": ["id PK", "transaction_id FK", "book_id FK", "borrowed_quantity > 0",
                            "UNIQUE(transaction, book)"],
        "return_transactions": ["id PK", "borrowing_transaction_id FK", "processed_by FK librarians",
                                "return_date"],
        "return_items": ["id PK", "return_transaction_id FK", "borrowing_item_id FK", "returned_quantity > 0"],
    }
    off = 0.4 * cm
    coords = {k: (x * cm, y * cm + off) for k, (x, y) in pos.items()}
    for name, (x, y) in coords.items():
        box(d, x, y, W, H, name, fields[name])

    def mid(name, side):
        x, y = coords[name]
        return {"top": (x + W / 2, y + H), "bottom": (x + W / 2, y), "left": (x, y + H / 2),
                "right": (x + W, y + H / 2)}[side]

    links = [
        ("librarians", "left", "user_accounts", "right", "1:1"),
        ("members", "top", "user_accounts", "bottom", "1:1"),
        ("membership_requests", "left", "members", "right", "0..1"),
        ("membership_requests", "top", "librarians", "bottom", "reviewed_by"),
        ("borrowing_transactions", "top", "members", "bottom", "N:1"),
        ("borrowing_items", "left", "borrowing_transactions", "right", "N:1"),
        ("borrowing_items", "top", "books", "bottom", "N:1"),
        ("return_transactions", "top", "borrowing_transactions", "bottom", "N:1"),
        ("return_items", "left", "return_transactions", "right", "N:1"),
        ("return_items", "top", "borrowing_items", "bottom", "N:1"),
    ]
    for a, sa, b, sb, label in links:
        (x1, y1), (x2, y2) = mid(a, sa), mid(b, sb)
        arrow(d, x1, y1, x2, y2, label)
    return d


def borrow_sequence_diagram():
    d = Drawing(16.4 * cm, 10.5 * cm)
    actors = ["Librarian\n(browser)", "views.borrow", "BorrowFormSet", "services.borrow_books",
              "selectors", "Database"]
    xs = [1.3 * cm + i * 2.85 * cm for i in range(len(actors))]
    top = d.height - 0.4 * cm
    for x, name in zip(xs, actors):
        for j, part in enumerate(name.split("\n")):
            d.add(String(x, top - j * 9, part, fontName="Helvetica-Bold", fontSize=7.2, fillColor=INK,
                         textAnchor="middle"))
        d.add(Line(x, top - 20, x, 0.3 * cm, strokeColor=LINE, strokeWidth=0.6, strokeDashArray=[2, 2]))
    steps = [
        (0, 1, "POST /circulation/borrow/<member_id>/"),
        (1, 2, "validate rows (book, quantity)"),
        (2, 1, "cleaned (book_id, qty) lines"),
        (1, 3, "borrow_books(member, librarian, items)"),
        (3, 5, "BEGIN; SELECT member FOR UPDATE"),
        (3, 5, "SELECT books FOR UPDATE (ordered by id)"),
        (3, 4, "member_outstanding_copies()  [BR-12]"),
        (3, 4, "book_outstanding_quantity()  [BR-05]"),
        (3, 5, "INSERT transaction (+14 days), items"),
        (5, 3, "COMMIT"),
        (3, 1, "BorrowingTransaction  (or BusinessRuleError)"),
        (1, 0, "302 redirect to loan detail + message"),
    ]
    y = top - 34
    for a, b, label in steps:
        arrow(d, xs[a], y, xs[b], y)
        lx = min(xs[a], xs[b]) + 4
        d.add(String(lx, y + 2.5, label, fontName="Helvetica", fontSize=6.4, fillColor=INK))
        y -= 0.72 * cm
    return d


def figure(drawing, caption):
    story.append(KeepTogether([drawing, Paragraph(caption, S["caption"])]))


# ---------------------------------------------------------------- page decorations

class GuideDoc(BaseDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, pagesize=A4, leftMargin=2.3 * cm, rightMargin=2.3 * cm,
                         topMargin=2.2 * cm, bottomMargin=2 * cm, title="LMS Technical Guide",
                         author="Mohamed El-Shenbaby", subject="Library Management System — Django implementation",
                         **kw)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="main")
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[frame], onPage=self._cover),
            PageTemplate(id="body", frames=[frame], onPage=self._decorate),
        ])

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style = flowable.style.name
            if style in ("h1", "h2"):
                level = 0 if style == "h1" else 1
                text = flowable.getPlainText()
                key = f"h{self.seq.nextf('heading')}"
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=level, closed=level > 0)
                self.notify("TOCEntry", (level, text, self.page, key))

    @staticmethod
    def _cover(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor("#0b0a09"))
        canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
        tones = ["#f0b27a", "#d9d4cb", "#ec9a78", "#f3e3be", "#d5dab8", "#f2c879", "#e4e2de",
                 "#3e4152", "#efe8da", "#f0a989", "#f5e6c0", "#c9d3ae"]
        heights = [5.2, 6.0, 5.6, 6.4, 5.0, 6.2, 5.4, 6.6, 5.8, 5.1, 6.3, 5.7]
        x = 2.3 * cm
        for tone, hh in zip(tones, heights):
            canvas.setFillColor(colors.HexColor(tone))
            canvas.roundRect(x, 3.2 * cm, 1.05 * cm, hh * cm, 2, fill=1, stroke=0)
            x += 1.13 * cm
        canvas.setFillColor(colors.HexColor("#4a3322"))
        canvas.rect(2.0 * cm, 2.75 * cm, A4[0] - 4 * cm, 0.45 * cm, fill=1, stroke=0)
        canvas.setFillColor(colors.HexColor("#f1ece2"))
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(2.3 * cm, A4[1] - 3 * cm, "TANTA UNIVERSITY  ·  SOFTWARE ENGINEERING PROJECT")
        canvas.setFont("Helvetica-Bold", 40)
        canvas.drawString(2.3 * cm, A4[1] - 6 * cm, "LIBRARY")
        canvas.drawString(2.3 * cm, A4[1] - 7.6 * cm, "MANAGEMENT")
        canvas.drawString(2.3 * cm, A4[1] - 9.2 * cm, "SYSTEM")
        canvas.setFont("Times-Italic", 22)
        canvas.setFillColor(colors.HexColor("#f0b27a"))
        canvas.drawString(2.3 * cm, A4[1] - 10.7 * cm, "Technical guide to the Django implementation")
        canvas.setFont("Helvetica", 10.5)
        canvas.setFillColor(colors.HexColor("#c9c3b8"))
        lines = [
            "How the project is built: architecture, every Django app, the database,",
            "the business logic, request flows, security, the interface and the tests.",
            "",
            f"Generated {dt.date.today():%d %B %Y}  ·  Repository: github.com/Elshenbaby/Library-Project-",
        ]
        for i, line in enumerate(lines):
            canvas.drawString(2.3 * cm, A4[1] - 12.2 * cm - i * 15, line)
        canvas.restoreState()

    @staticmethod
    def _decorate(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.5)
        canvas.line(doc.leftMargin, A4[1] - 1.5 * cm, A4[0] - doc.rightMargin, A4[1] - 1.5 * cm)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(doc.leftMargin, A4[1] - 1.3 * cm, "Library Management System — Technical Guide")
        canvas.drawRightString(A4[0] - doc.rightMargin, A4[1] - 1.3 * cm, "Django implementation")
        canvas.drawCentredString(A4[0] / 2, 1.1 * cm, str(doc.page))
        canvas.restoreState()


# ================================================================ CONTENT

from reportlab.platypus import NextPageTemplate  # noqa: E402

story.append(NextPageTemplate("body"))
story.append(PageBreak())

toc = TableOfContents()
toc.levelStyles = [
    ParagraphStyle("toc0", fontName="Helvetica-Bold", fontSize=10.5, leading=15, leftIndent=0,
                   textColor=INK, spaceBefore=4),
    ParagraphStyle("toc1", fontName="Helvetica", fontSize=9, leading=12, leftIndent=14, textColor=MUTED),
]
story.append(Paragraph("Contents", S["h1"]))
story.append(toc)

# ---------------------------------------------------------------- 1
H1("1. Introduction")
P("This guide explains, in full, how the Library Management System (LMS) for Tanta University is built. "
  "It is written for anyone who needs to understand, present, maintain or extend the project: what each "
  "part of the Django application does, why it is organised the way it is, how every business rule from "
  "the project handoff is enforced in code, and how a request travels from the browser to the database "
  "and back.")
P("The functional design comes from the document <b>LMS Project Handoff — Working Draft v1.0</b> "
  "(<font face='Courier'>LMS_Project_Handoff_Complete.pdf</font> in the repository). That document defines "
  "the actors, the 39 functional requirements (FR-01 to FR-39), 14 business rules (BR-01 to BR-14), 11 "
  "non-functional requirements (NFR-01 to NFR-11), 13 acceptance criteria (AC-01 to AC-13), 8 use cases "
  "(UC-01 to UC-08) and a proposed nine-table database. The code keeps those identifiers in comments, "
  "error codes and test names so every rule can be traced.")
H2("1.1 What the system does")
bullets([
    "<b>Visitors</b> search and browse the catalog (title, author, ISBN, category), see live availability "
    "and submit a membership request (name, email, phone).",
    "<b>Librarians</b> maintain the catalog and quantities, approve or reject membership requests (approval "
    "creates the member's login), manage members, record borrowing and returns (including partial returns) "
    "and watch a dashboard of stock, active loans, overdue loans and pending requests.",
    "<b>Members</b> log in to see their own active loans, due dates and full borrowing history. They do not "
    "borrow online: every loan is recorded by a librarian at the desk (BR-03).",
])
H2("1.2 Scope boundaries (from the handoff)")
bullets([
    "In scope: digital catalog, membership requests and review, member management, quantity-based "
    "circulation with multi-book loans and partial returns, member self-service views, librarian dashboard.",
    "Out of scope: fines, reservations, online payments, inter-library loans, advanced notifications, and "
    "tracking individual physical copies. Reading inside the library is offline. Local execution is enough "
    "for the demonstration.",
])
H2("1.3 The finalized rules this code must never break")
table(["Rule", "Meaning", "Where it lives"], [
    ["BR-04 / FR-20", "Loan period is 14 calendar days", "circulation/constants.py: LOAN_PERIOD_DAYS = 14"],
    ["BR-12 / FR-39", "Max 5 outstanding copies per member, across all loans",
     "circulation/constants.py: MAX_OUTSTANDING_COPIES = 5"],
    ["Section 6", "Inventory is quantity-based (no copy IDs)", "books.total_quantity; availability derived"],
    ["BR-03", "Only librarians process borrowing and returns", "@librarian_required on circulation views"],
    ["FR-23", "Partial returns are supported", "return_transactions + return_items tables"],
    ["BR-13", "Membership is indefinite until manually deactivated", "members.status, set only by librarians"],
], [2.6, 6.2, 7.6])

# ---------------------------------------------------------------- 2
H1("2. Technology stack")
P("The handoff named FastAPI, SQLAlchemy and Alembic. The project owner chose to keep <b>Django</b>, which "
  "provides the same three pieces in one framework: a web layer (views/URLs), an ORM (models) and a "
  "migrations system. The architecture, rules and database design follow the handoff exactly; only the "
  "framework differs.")
table(["Technology", "Role in this project", "Handoff equivalent"], [
    ["Python 3.12", "Programming language", "Python"],
    ["Django 5.1", "Web framework: URL routing, views, forms, templates, auth, sessions, admin, CSRF",
     "FastAPI + Jinja2"],
    ["Django ORM", "Models, queries, transactions, row locking", "SQLAlchemy"],
    ["Django migrations", "Versioned schema changes (apps/*/migrations/)", "Alembic"],
    ["Django forms", "Input validation and error display", "Pydantic"],
    ["SQLite", "Default database (file db.sqlite3) for local demos", "—"],
    ["PostgreSQL 16", "Optional production-style DB via DATABASE_URL and docker-compose.yml", "PostgreSQL"],
    ["Bootstrap 5.3 + base.css", "Layout utilities and the custom 'night library' design", "Bootstrap"],
    ["pytest + pytest-django", "Automated tests (51 tests)", "Pytest"],
    ["python-dotenv", "Loads settings from .env", "—"],
    ["Git + GitHub", "Version control (github.com/Elshenbaby/Library-Project-)", "Git + GitHub"],
], [3.6, 8.4, 4.4])

# ---------------------------------------------------------------- 3
H1("3. Running the project")
H2("3.1 First-time setup")
code_block("""cd "~/Desktop/Uni/software engineering/project"
python3.12 -m venv .venv            # create an isolated Python environment
source .venv/bin/activate           # activate it (do this in every new terminal)
pip install -r requirements.txt     # install Django, pytest, ...
cp .env.example .env                # local settings (secret key, debug, database)
python manage.py migrate            # create all database tables
python manage.py seed_demo          # optional: load demo books, members, loans
python manage.py runserver          # start http://127.0.0.1:8000/""", "Terminal")
note("<b>Common error:</b> <font face='Courier'>zsh: command not found: python</font> means the virtual "
     "environment is not active. macOS only ships <font face='Courier'>python3</font>; after "
     "<font face='Courier'>source .venv/bin/activate</font> the <font face='Courier'>python</font> command "
     "points to the project's interpreter.")
H2("3.2 Management commands")
table(["Command", "What it does"], [
    ["python manage.py migrate", "Applies migrations: creates/updates the tables."],
    ["python manage.py runserver", "Development web server with auto-reload."],
    ["python manage.py create_librarian --username U --name \"N\"",
     "Creates a librarian (user_accounts row with role LIBRARIAN + librarians profile). Prompts for a "
     "password and validates its strength."],
    ["python manage.py createsuperuser", "Creates a Django admin superuser (also a librarian) for /admin/."],
    ["python manage.py seed_demo [--reset]",
     "Loads a full demo dataset through the service layer. --reset wipes LMS data first."],
    ["pytest", "Runs the automated test suite."],
], [6.6, 9.8], code_cols=(0,))
H2("3.3 Demo accounts (after seed_demo)")
P("All demo accounts use the password <font face='Courier'>Str0ng-pass-123</font>.")
table(["Username", "Role", "Scenario"], [
    ["librarian", "Librarian", "Head Librarian; full management access"],
    ["mona", "Librarian", "Second librarian; some loans/returns are 'processed by Mona'"],
    ["sara", "Member", "1 overdue loan, 1 partially returned loan, returned history"],
    ["omar", "Member", "At the 5-copy limit (cannot borrow more); 1 overdue loan"],
    ["laila", "Member", "No current loans; full borrowing history"],
    ["nour", "Member", "New member with no loans; use for borrowing tests"],
    ["youssef", "Member", "Deactivated: cannot log in or borrow"],
], [3, 3, 10.4], code_cols=(0,))
H2("3.4 Configuration (.env)")
code(".env.example")

# ---------------------------------------------------------------- 4
H1("4. Django in five minutes")
P("This chapter explains the Django concepts the rest of the guide relies on. Skip it if you already "
  "know Django.")
table(["Concept", "What it is", "In this project"], [
    ["Project", "The configuration package: settings, root URLs, WSGI/ASGI entry points.", "config/"],
    ["App", "A self-contained module with its own models, views, URLs, templates, migrations.",
     "apps/accounts, catalog, membership, circulation, dashboard, common"],
    ["Model", "A Python class mapped to a database table; each attribute is a column.",
     "apps/*/models.py (e.g. Book -> table books)"],
    ["Migration", "A versioned script that creates or alters tables to match the models.",
     "apps/*/migrations/0001_initial.py"],
    ["QuerySet", "A lazy database query built in Python (filter, annotate, aggregate).",
     "apps/*/selectors.py"],
    ["View", "A function that receives an HttpRequest and returns an HttpResponse.", "apps/*/views.py"],
    ["URLconf", "Maps URL patterns to views; namespaced per app (e.g. catalog:detail).",
     "config/urls.py + apps/*/urls.py"],
    ["Form", "Declares fields, validates input, produces cleaned_data or errors.", "apps/*/forms.py"],
    ["Template", "HTML with {{ variables }} and {% tags %}, rendered by views.", "templates/"],
    ["Middleware", "Code that wraps every request (sessions, auth, CSRF, messages).", "settings.MIDDLEWARE"],
    ["Auth", "Users, password hashing, login sessions, login_required.",
     "Custom user model accounts.UserAccount"],
], [2.6, 7.2, 6.6])
H2("4.1 Life of a request")
numbered([
    "The browser sends e.g. <font face='Courier'>GET /catalog/?q=clean</font>.",
    "Middleware loads the session, the logged-in user (<font face='Courier'>request.user</font>) and "
    "CSRF protection.",
    "The URL resolver matches <font face='Courier'>/catalog/</font> in config/urls.py, follows "
    "<font face='Courier'>include('apps.catalog.urls')</font> and finds <font face='Courier'>views.search</font>.",
    "The view validates query parameters with a form, then calls the data layer "
    "(<font face='Courier'>selectors.search_books</font>) or, for writes, the business layer (services).",
    "The view renders a template with a context dictionary; the template extends base.html.",
    "Django returns the HTML response; for successful POSTs the view returns a redirect "
    "(Post/Redirect/Get) so refreshing the page does not resubmit the form.",
])

# ---------------------------------------------------------------- 5
H1("5. Architecture")
P("The system is a <b>modular monolith</b> (handoff section 13): one deployable Django project split into "
  "cohesive functional modules (apps), and inside each module into layers. NFR-07 requires that routes, "
  "business logic, data access and validation are separated; each app therefore uses the same files with "
  "the same responsibilities.")
figure(layers_diagram(), "Figure 1 — Layers. Each request passes down through the layers and the response comes back up.")
H2("5.1 Layer responsibilities")
table(["File", "Layer", "Allowed to", "Not allowed to"], [
    ["urls.py", "Routing", "Map URL patterns to views", "Contain logic"],
    ["views.py", "Controller", "Check access, bind forms, call services/selectors, choose template or "
     "redirect, show messages", "Enforce business rules or write raw queries"],
    ["forms.py", "Validation", "Check formats, required fields, ranges; friendly field errors",
     "Change data"],
    ["services.py", "Business logic", "Enforce BR rules, open transactions, lock rows, create/update rows, "
     "raise BusinessRuleError", "Know about HTTP, requests or templates"],
    ["selectors.py", "Data access (read)", "Build QuerySets and compute derived values", "Change data"],
    ["models.py", "Data model", "Define tables, constraints, simple properties", "Contain workflows"],
    ["templates/", "Presentation", "Display context data", "Query the database or decide rules"],
], [2.4, 2.6, 6.4, 5.0], code_cols=(0,))
note("Because services never touch HTTP, the same rules apply whether an operation comes from a web form, "
     "a management command (seed_demo uses the services) or a test. A rule is written once.")
H2("5.2 Functional modules")
table(["App", "Handoff module", "Use cases", "Tables owned"], [
    ["apps.accounts", "Authentication", "Access precondition for UC-02, 04-08", "user_accounts, librarians"],
    ["apps.catalog", "Catalog Management", "UC-01, UC-02", "books"],
    ["apps.membership", "Membership + Member Management", "UC-03, UC-04, UC-05",
     "membership_requests, members"],
    ["apps.circulation", "Circulation + Member Services", "UC-06, UC-07",
     "borrowing_transactions, borrowing_items, return_transactions, return_items"],
    ["apps.dashboard", "Dashboard / Administration", "UC-08", "— (read-only)"],
    ["apps.common", "Shared", "—", "— (exceptions, form mixin, home, health, seed_demo)"],
], [3.0, 4.2, 4.0, 5.2], code_cols=(0, 3))
H2("5.3 Dependencies between modules")
bullets([
    "<b>catalog -> circulation.selectors</b>: a book's availability depends on loans, so catalog asks "
    "circulation for outstanding quantities.",
    "<b>membership -> accounts</b>: approving a request creates a user account; reviewed_by references a "
    "librarian.",
    "<b>circulation -> catalog, membership, accounts</b>: a loan links a member, books and the librarian.",
    "<b>dashboard -> catalog, membership, circulation</b>: read-only summaries.",
    "Models reference other apps by string (<font face='Courier'>\"catalog.Book\"</font>) to avoid "
    "circular imports.",
])
H2("5.4 Folder structure")
code_block("""project/
├── config/                  Django project: settings.py, urls.py, wsgi.py, asgi.py
├── apps/
│   ├── accounts/            UserAccount, Librarian, login/logout/password, role decorators
│   │   └── management/commands/create_librarian.py
│   ├── catalog/             Book, search, availability, catalog maintenance
│   │   └── templatetags/catalog_extras.py   spine colour/height filters
│   ├── membership/          MembershipRequest, Member, approval, member management
│   ├── circulation/         loans, items, returns, member loan views, constants
│   ├── dashboard/           librarian summary
│   └── common/              BusinessRuleError, BootstrapFormMixin, home, health,
│                            context processor, management/commands/seed_demo.py
├── templates/               base.html, home.html, includes/, and one folder per app
├── static/css/base.css      design system
├── tests/                   pytest suite (51 tests) + conftest.py fixtures
├── docs/                    architecture.md, this guide (docs/guide/)
├── manage.py                Django command-line entry point
├── requirements.txt         runtime + test dependencies
├── docker-compose.yml       optional PostgreSQL
└── LMS_Project_Handoff_Complete.pdf""", "Repository layout")

# ---------------------------------------------------------------- 6
H1("6. Configuration")
H2("6.1 settings.py")
P("Settings are read from environment variables (loaded from <font face='Courier'>.env</font> by "
  "python-dotenv) so secrets never live in the code. Key decisions:")
table(["Setting", "Value", "Why"], [
    ["INSTALLED_APPS", "Django contrib apps + the six project apps", "Registers models, templates, commands"],
    ["AUTH_USER_MODEL", "\"accounts.UserAccount\"", "Use the handoff's user_accounts table as Django's user"],
    ["LOGIN_URL", "\"accounts:login\"", "Where login_required sends anonymous users"],
    ["DATABASES", "SQLite unless DATABASE_URL is set (then PostgreSQL)", "Zero-setup demo, real DB optional"],
    ["TEMPLATES.DIRS", "BASE_DIR / \"templates\"", "One project-wide template folder"],
    ["context_processors", "+ apps.common.context_processors.library_rules",
     "Makes LOAN_PERIOD_DAYS / MAX_OUTSTANDING_COPIES available in every template"],
    ["AUTH_PASSWORD_VALIDATORS", "Django's 4 validators", "Rejects weak, common, numeric or similar passwords"],
    ["USE_TZ / TIME_ZONE", "True / UTC", "Timestamps stored in UTC; dates via timezone.localdate()"],
], [3.6, 5.6, 7.2], code_cols=(0, 1))
code("config/settings.py", "_database_from_url")
H2("6.2 Root URL configuration")
code("config/urls.py")

# ---------------------------------------------------------------- 7
H1("7. Database design")
P("The schema implements the nine tables proposed in handoff section 14, with the same table names, "
  "columns and constraints. Django adds its own tables for sessions, permissions and migrations; those are "
  "infrastructure and are not part of the LMS design.")
figure(er_diagram(), "Figure 2 — The nine LMS tables and their relationships (arrows point from the table holding the foreign key).")
H2("7.1 Tables")
schema = [
    ("user_accounts", "accounts.UserAccount", [
        "id PK", "username VARCHAR(150) UNIQUE NOT NULL", "password: salted PBKDF2 hash (NFR-02)",
        "role: MEMBER | LIBRARIAN (CHECK constraint)", "is_active BOOLEAN DEFAULT true", "created_at TIMESTAMP",
        "plus Django auth columns: last_login, is_superuser (and permission link tables)"]),
    ("librarians", "accounts.Librarian", ["id PK", "user_account_id FK -> user_accounts UNIQUE NOT NULL",
                                          "name NOT NULL"]),
    ("members", "membership.Member", [
        "id PK", "user_account_id FK -> user_accounts UNIQUE NOT NULL", "name, phone NOT NULL",
        "email UNIQUE NOT NULL", "status: ACTIVE | INACTIVE (CHECK)", "membership_date DATE"]),
    ("membership_requests", "membership.MembershipRequest", [
        "id PK", "name, email, phone NOT NULL", "status: PENDING | APPROVED | REJECTED (CHECK, indexed)",
        "submitted_at TIMESTAMP", "reviewed_at NULL", "reviewed_by FK -> librarians NULL",
        "member_id FK -> members UNIQUE NULL"]),
    ("books", "catalog.Book", [
        "id PK", "title, author, category NOT NULL (indexed)", "isbn UNIQUE NULL (unique only when provided)",
        "total_quantity INTEGER CHECK >= 0"]),
    ("borrowing_transactions", "circulation.BorrowingTransaction", [
        "id PK", "member_id FK -> members", "processed_by FK -> librarians", "borrowing_date DATE",
        "due_date DATE (indexed; CHECK due_date >= borrowing_date)",
        "status: ACTIVE | PARTIALLY_RETURNED | RETURNED (CHECK, indexed)"]),
    ("borrowing_items", "circulation.BorrowingItem", [
        "id PK", "transaction_id FK -> borrowing_transactions", "book_id FK -> books",
        "borrowed_quantity CHECK > 0", "UNIQUE(transaction_id, book_id)"]),
    ("return_transactions", "circulation.ReturnTransaction", [
        "id PK", "borrowing_transaction_id FK -> borrowing_transactions", "processed_by FK -> librarians",
        "return_date TIMESTAMP"]),
    ("return_items", "circulation.ReturnItem", [
        "id PK", "return_transaction_id FK -> return_transactions", "borrowing_item_id FK -> borrowing_items",
        "returned_quantity CHECK > 0"]),
]
table(["Table", "Django model", "Columns and constraints"],
      [[t, m.replace(".", ".<br/>"), "<br/>".join(cols)] for t, m, cols in schema], [4.0, 4.0, 8.4],
      code_cols=(0, 1))
H2("7.2 Derived values (never stored)")
P("Stored counters drift out of sync; the handoff therefore derives availability from the loan records. "
  "Every number on screen is computed from these formulas at query time:")
code_block("""Outstanding (book)       = SUM(borrowing_items.borrowed_quantity  for the book)
                         - SUM(return_items.returned_quantity      for that book's items)
Available quantity       = books.total_quantity - Outstanding (book)

Outstanding (member)     = SUM(borrowed_quantity)  over the member's borrowing items
                         - SUM(returned_quantity)  over returns of those items      (limit: 5)

Outstanding (item)       = borrowed_quantity - SUM(returned_quantity of its return items)

Overdue transaction      = status in (ACTIVE, PARTIALLY_RETURNED)  AND  due_date < today""",
           "Formulas (handoff sections 6 and 14.1)")
P("Because the status is updated in the same database transaction as every return, an open status "
  "(ACTIVE or PARTIALLY_RETURNED) always means at least one copy is still outstanding, which is why the "
  "overdue check can use the status.")
H2("7.3 Why separate return tables?")
P("The class diagram in the handoff had a single <font face='Courier'>returnedQuantity</font> column, which "
  "can only store a total. The agreed nine-table design records <b>each return event</b> "
  "(<font face='Courier'>return_transactions</font>, with its date and librarian) and <b>what came back</b> "
  "(<font face='Courier'>return_items</font>). A loan of 3 copies returned as 1 + 2 on different days keeps "
  "both events and both dates.")
H2("7.4 Deletion policy")
P("Every foreign key uses <font face='Courier'>on_delete=PROTECT</font>: the database refuses to delete a "
  "row that other rows still reference. This preserves history (FR-28): you cannot delete a member with "
  "loans, a librarian who processed transactions, or a book that appears in any loan.")

# ---------------------------------------------------------------- 8
H1("8. The apps in detail")

H2("8.1 accounts — authentication")
P("<b>UserAccount</b> replaces Django's default user. It extends <font face='Courier'>AbstractBaseUser</font> "
  "(password hashing, last_login) and <font face='Courier'>PermissionsMixin</font> (superuser flag for the "
  "admin). It adds the handoff columns <font face='Courier'>role</font>, <font face='Courier'>is_active</font> "
  "and <font face='Courier'>created_at</font>, and maps to the table <font face='Courier'>user_accounts</font>. "
  "A <b>Librarian</b> profile (table <font face='Courier'>librarians</font>) is linked one-to-one; members get "
  "a Member profile in the membership app.")
code("apps/accounts/models.py", "UserAccount")
P("<font face='Courier'>is_staff</font> is a property returning <font face='Courier'>is_superuser</font>: only "
  "superusers can open the Django admin at /admin/, while LMS librarian access is decided by "
  "<font face='Courier'>role</font>. The manager's <font face='Courier'>create_superuser</font> also creates a "
  "Librarian profile so a superuser can use the librarian pages.")
H3("Role-based access control")
code("apps/accounts/decorators.py")
P("<font face='Courier'>login_required</font> redirects anonymous visitors to the login page; a logged-in "
  "user with the wrong role gets <b>403 Forbidden</b> (AC-12). The profile check "
  "(<font face='Courier'>hasattr(u, 'librarian')</font>) guarantees views can safely use "
  "<font face='Courier'>request.user.librarian</font> or <font face='Courier'>request.user.member</font>.")
H3("Login, logout, password change")
code("apps/accounts/views.py", "LoginView")
bullets([
    "One login page serves both roles (FR-29, FR-33); after login librarians go to the dashboard and "
    "members to My loans.",
    "Django's <font face='Courier'>AuthenticationForm</font> refuses accounts with "
    "<font face='Courier'>is_active=False</font>, which is how deactivated members are locked out.",
    "Logout is a POST (CSRF-protected) form in the header. Password change uses Django's view with the "
    "project's styled form, so members can replace their temporary password.",
])

H2("8.2 catalog — books, search and availability (UC-01, UC-02)")
code("apps/catalog/models.py", "Book")
H3("Selectors: search with availability")
P("Availability is attached to each book with SQL subqueries, so a whole search result is computed in "
  "one query instead of one query per book:")
code("apps/circulation/selectors.py", "annotate_book_outstanding")
code("apps/catalog/selectors.py", "search_books")
H3("Services: maintenance rules")
code("apps/catalog/services.py", "update_book")
code("apps/catalog/services.py", "remove_book")
bullets([
    "<b>BR-06</b>: total quantity cannot be set below the copies currently on loan, otherwise available "
    "quantity would become negative.",
    "<b>BR-14</b>: every book with borrowing history is kept, including books whose loans are fully "
    "returned. Only books without history can be removed. Books with copies still on loan get a specific "
    "message; both cases report BR-14.",
    "This also satisfies <b>FR-28</b>: deleting a borrowed book would destroy historical records.",
    "<font face='Courier'>select_for_update()</font> locks the book row during the check so a concurrent loan "
    "cannot slip in between the check and the update.",
])
H3("Form validation")
P("<font face='Courier'>BookForm</font> strips spaces and hyphens from ISBNs, accepts 10-digit (last char may "
  "be X) or 13-digit ISBNs, stores an empty ISBN as NULL (so several books may have none while provided "
  "ISBNs stay unique) and trims title/author/category.")
H3("Views and pages")
table(["URL", "View", "Access", "Purpose"], [
    ["/catalog/", "search", "Public", "Search + 'The shelf' / 'A list' views"],
    ["/catalog/books/&lt;id&gt;/", "detail", "Public", "Book details and live availability"],
    ["/catalog/manage/", "manage", "Librarian", "Catalog table with edit/remove"],
    ["/catalog/manage/add/", "add", "Librarian", "Add book (FR-04)"],
    ["/catalog/manage/&lt;id&gt;/edit/", "edit", "Librarian", "Update info and quantity (FR-05, FR-07)"],
    ["/catalog/manage/&lt;id&gt;/remove/", "confirm_remove / remove", "Librarian", "Confirm, then POST to remove"],
], [4.6, 3.4, 2.2, 6.2], code_cols=(0, 1))

H2("8.3 membership — requests and members (UC-03, UC-04, UC-05)")
P("A <b>MembershipRequest</b> is what a visitor submits; a <b>Member</b> exists only after approval. Keeping "
  "them separate preserves every request, including rejected ones (BR-10), and records who reviewed it "
  "and when.")
H3("Account provisioning (agreed design, handoff 14.2)")
P("When a librarian approves a request, the system creates the member's login immediately. The librarian "
  "chooses a username and a temporary password and gives them to the member in person; the member can "
  "change the password after logging in. This avoids email verification and invitation links.")
code("apps/membership/services.py", "approve_request")
bullets([
    "<font face='Courier'>@transaction.atomic</font>: account, member and request update succeed or fail "
    "together; there is never a member without a login or an approved request without a member.",
    "<font face='Courier'>_lock_pending</font> locks the request row and refuses anything not PENDING, so two "
    "librarians cannot approve the same request twice.",
    "Emails are normalised to lower case; duplicates are refused at submission and again at approval.",
])
H3("Member management")
code("apps/membership/services.py", "set_member_status")
P("Deactivation (FR-15) sets <font face='Courier'>members.status = INACTIVE</font> and disables the login "
  "account. The member can no longer log in (and any open session ends) or borrow (BR-01). Their history is "
  "kept, and outstanding copies can still be returned. Reactivation reverses both. Membership never expires "
  "on its own (BR-13).")
H3("Views and pages")
table(["URL", "Access", "Purpose"], [
    ["/membership/apply/", "Public", "Membership request form (FR-09); stored as PENDING (FR-10)"],
    ["/membership/requests/", "Librarian", "Pending requests (FR-11); ?show=all for history"],
    ["/membership/requests/&lt;id&gt;/", "Librarian", "Approve with username + temporary password (FR-12, FR-13)"],
    ["/membership/requests/&lt;id&gt;/reject/", "Librarian (POST)", "Reject; stays recorded (BR-10)"],
    ["/membership/members/", "Librarian", "Search members by name, email, phone, username, status"],
    ["/membership/members/&lt;id&gt;/", "Librarian", "Edit details (FR-14), outstanding copies, recent loans"],
    ["/membership/members/&lt;id&gt;/deactivate/ | reactivate/", "Librarian (POST)", "Change status (FR-15)"],
], [6.2, 2.8, 7.4], code_cols=(0,))

H2("8.4 circulation — borrowing, returns, member views (UC-06, UC-07)")
P("This is the core of the system. Four models represent the loan lifecycle:")
table(["Model", "Represents"], [
    ["BorrowingTransaction", "One visit to the desk: member, librarian, borrowing date, due date, status"],
    ["BorrowingItem", "One book line in that transaction with its quantity (a book appears once per loan)"],
    ["ReturnTransaction", "One return event for a loan: when, and which librarian processed it"],
    ["ReturnItem", "How many copies of one borrowing item came back in that event"],
], [4.2, 12.2], code_cols=(0,))
H3("Borrowing — services.borrow_books")
code("apps/circulation/services.py", "borrow_books")
P("Step by step, the function enforces:")
numbered([
    "Duplicate book lines are merged and quantities must be positive whole numbers.",
    "At least one book is required; the member must exist (BR-09).",
    "The member row is locked; the member and their login must be active (BR-01, AC-03).",
    "The requested book rows are locked in id order (a fixed lock order prevents deadlocks) and must exist (BR-09).",
    "Current outstanding copies + requested copies must not exceed 5 (BR-12, FR-39, AC-13).",
    "For each book the requested quantity must not exceed available stock (FR-18, FR-22, BR-05, AC-08). "
    "Because availability is derived, it can never go negative (BR-06, NFR-04).",
    "The transaction is created with today's date and due date = today + 14 days (FR-19, FR-20, AC-06), "
    "status ACTIVE, then one BorrowingItem per book. Available quantity drops automatically (FR-21, AC-07).",
])
figure(borrow_sequence_diagram(), "Figure 3 — Borrowing sequence: view, form, service, selectors and database.")
H3("Returns — services.process_return")
code("apps/circulation/services.py", "process_return")
bullets([
    "The loan row is locked; a fully returned loan cannot be returned again.",
    "Every returned item must belong to this loan (FR-24) and quantity must not exceed what is outstanding "
    "for that item (BR-11, AC-10).",
    "A ReturnTransaction (date, librarian) and its ReturnItems are recorded (FR-25); stock rises "
    "automatically (FR-26, BR-08, AC-09).",
    "Status becomes RETURNED when nothing remains, otherwise PARTIALLY_RETURNED (FR-27).",
])
H3("Selectors — history and overdue")
code("apps/circulation/selectors.py", "overdue_transactions")
P("<font face='Courier'>_with_details</font> prefetches items (annotated with returned/outstanding "
  "quantities), books, returns and return items, so a list of loans renders with a fixed small number of "
  "queries rather than one per row.")
H3("Forms")
bullets([
    "<b>BorrowFormSet</b>: five rows (the maximum a member could borrow), each a book dropdown (only books "
    "with available copies, labelled with availability) and a quantity. Blank rows are ignored; a book "
    "without a quantity (or the reverse) is an error.",
    "<b>ReturnForm</b>: builds one quantity field per item that still has outstanding copies, with "
    "min 0 and max = outstanding, so the browser and the server both stop over-returns.",
])
H3("Views and pages")
table(["URL", "Access", "Purpose"], [
    ["/circulation/", "Librarian", "Active loans (earliest due first); ?show=overdue | all"],
    ["/circulation/borrow/", "Librarian", "Find the member to lend to (FR-16)"],
    ["/circulation/borrow/&lt;member_id&gt;/", "Librarian", "Eligibility, remaining allowance, book rows (FR-17)"],
    ["/circulation/loans/&lt;id&gt;/", "Librarian", "Items, outstanding quantities, return history"],
    ["/circulation/loans/&lt;id&gt;/return/", "Librarian", "Full or partial return (FR-23)"],
    ["/my/loans/", "Member", "Own active loans + due dates (FR-30, FR-31)"],
    ["/my/history/", "Member", "Own complete borrowing history (FR-32)"],
], [5.8, 2.4, 8.2], code_cols=(0,))
note("<b>NFR-03 (members see only their own data):</b> the member views never take a member id from the URL. "
     "They always use <font face='Courier'>request.user.member</font>, so there is no URL a member could "
     "change to see someone else's loans.")

H2("8.5 dashboard — library summary (UC-08)")
code("apps/dashboard/selectors.py", "dashboard_summary")
P("The dashboard shows titles and copies, available and on-loan copies (FR-35), active transactions "
  "(FR-36), registered/active members and pending requests (FR-37) and overdue transactions (FR-38), "
  "followed by the overdue list, the active loans due soonest and the pending requests. It changes no data.")

H2("8.6 common — shared pieces")
table(["Piece", "Purpose"], [
    ["exceptions.BusinessRuleError", "Raised by services; carries a readable message and the rule id "
     "(e.g. \"BR-05\") that tests assert on."],
    ["forms.BootstrapFormMixin", "Adds Bootstrap CSS classes to every form widget."],
    ["context_processors.library_rules", "Exposes the 14-day and 5-copy constants to all templates."],
    ["views.home / views.health", "Home page with a shelf of books; /health/ returns {\"status\": \"ok\"}."],
    ["management/commands/seed_demo.py", "Demo dataset built through the services (chapter 13)."],
], [5.4, 11.0], code_cols=(0,))
code("apps/common/exceptions.py", "BusinessRuleError")

# ---------------------------------------------------------------- 9
H1("9. Business rules: where each one is enforced")
P("Rules are enforced in layers (defence in depth): forms give friendly errors, services are the single "
  "source of truth, and database constraints are a final safety net if anything bypasses the services.")
table(["Rule", "Statement", "Enforced in"], [
    ["BR-01", "Only approved, active members may borrow", "services.borrow_books (member + account active); "
     "Member exists only after approval"],
    ["BR-02", "Only librarians approve/reject requests", "@librarian_required on request views"],
    ["BR-03", "Only librarians process borrowing and returns", "@librarian_required on circulation views"],
    ["BR-04", "Borrowing period is 14 days", "LOAN_PERIOD_DAYS in borrow_books"],
    ["BR-05", "Loan cannot exceed available stock", "borrow_books stock check; form lists available books only"],
    ["BR-06", "Available quantity cannot go negative", "Derived availability; update_book check; "
     "CHECK total_quantity >= 0"],
    ["BR-07", "Borrowing decreases available quantity", "Derived from new borrowing_items"],
    ["BR-08", "Returns increase available quantity", "Derived from new return_items"],
    ["BR-09", "Valid member and books required", "borrow_books existence checks; FKs"],
    ["BR-10", "Rejected requests stay recorded", "reject_request only changes status; no Member created"],
    ["BR-11", "Cannot return more than outstanding", "process_return check; ReturnForm max; CHECK > 0"],
    ["BR-12", "Max 5 outstanding copies per member", "MAX_OUTSTANDING_COPIES in borrow_books"],
    ["BR-13", "Membership indefinite until deactivated", "No expiry logic; status changed only by librarians"],
    ["BR-14", "Keep every book with borrowing history; delete only books without history",
     "catalog.services.remove_book; PROTECT FKs"],
], [1.6, 5.2, 9.6])

# ---------------------------------------------------------------- 10
H1("10. Key flows, step by step")
H2("10.1 Visitor becomes a member")
numbered([
    "Visitor opens /membership/apply/ and submits name, email, phone.",
    "MembershipRequestForm validates formats; services.submit_request refuses an email that already "
    "belongs to a member or has a pending request, then stores the request as PENDING.",
    "A librarian opens Requests, selects the request, enters a username and temporary password.",
    "services.approve_request (one transaction) creates the MEMBER login, the Member (ACTIVE, today's "
    "membership date) and marks the request APPROVED with reviewer and time.",
    "The librarian gives the credentials to the member, who logs in and lands on My loans.",
])
H2("10.2 Borrowing at the desk")
numbered([
    "Librarian: Circulation -> New borrowing -> search the member.",
    "The borrow page shows membership status, outstanding copies (x / 5) and how many more can be borrowed.",
    "Librarian picks books and quantities and confirms; services.borrow_books checks every rule (8.4).",
    "On success the loan page opens with the due date; on a rule violation an error message explains why "
    "(for example 'borrowing 1 more would exceed the limit of 5').",
])
H2("10.3 Returning (full or partial)")
numbered([
    "Librarian opens the loan (from Circulation, the dashboard or the member page) and clicks Process return.",
    "The form lists each book with copies outstanding; the librarian enters how many came back now.",
    "services.process_return records the return event, updates the status and the stock rises.",
    "The loan page shows every return event with its date and librarian.",
])
H2("10.4 Member checks their loans")
numbered([
    "Member logs in; My loans lists open loans with due dates, overdue loans flagged in red.",
    "History lists every transaction, including fully returned ones, with returned quantities.",
])

# ---------------------------------------------------------------- 11
H1("11. Transactions and concurrency (NFR-05)")
P("Two librarians might lend the last copy of a book at the same moment. Without care, both could read "
  "'1 available' and both create a loan. The services prevent this:")
bullets([
    "<font face='Courier'>@transaction.atomic</font> wraps each operation: all writes commit together or "
    "none do.",
    "<font face='Courier'>select_for_update()</font> locks the rows the decision depends on (member, books, "
    "or the loan). A second concurrent operation waits until the first commits, then re-reads fresh data "
    "and sees the copy is gone.",
    "Books are always locked in ascending id order, so two loans touching the same books cannot deadlock.",
    "On PostgreSQL these are real row locks. SQLite locks the whole database for writes, which is also safe "
    "for a single-machine demo.",
])

# ---------------------------------------------------------------- 12
H1("12. Security")
table(["Requirement", "How it is met"], [
    ["NFR-01 / AC-12: only librarians perform management",
     "@librarian_required on every management view; anonymous -> login redirect, wrong role -> 403"],
    ["NFR-02: secure password storage",
     "Django's salted PBKDF2-SHA256 hashing; strength validators on temporary and new passwords"],
    ["NFR-03: members see only their own data", "Member views use request.user.member, never an id from the URL"],
    ["CSRF", "CsrfViewMiddleware; every POST form includes {% csrf_token %}; logout is a POST"],
    ["Deactivated accounts", "is_active=False blocks login and invalidates existing sessions"],
    ["State-changing requests", "Remove, reject, deactivate, reactivate accept POST only (require_POST)"],
    ["Secrets", "SECRET_KEY and DATABASE_URL come from .env, which is git-ignored"],
    ["Admin", "/admin/ is limited to superusers (is_staff mirrors is_superuser)"],
], [5.4, 11.0])

# ---------------------------------------------------------------- 13
H1("13. Presentation layer")
H2("13.1 Templates")
bullets([
    "<b>base.html</b>: page shell — fonts, Bootstrap, base.css, header navigation that changes by role "
    "(visitor / member / librarian), flash messages, footer with the loan rules.",
    "<b>includes/form_fields.html</b>: renders any form with labels, help text and errors.",
    "<b>catalog/includes/shelf.html</b> and <b>book_table.html</b>, <b>circulation/includes/loan_table.html</b> "
    "and <b>loan_status.html</b>, <b>membership/includes/request_status.html</b>: reusable fragments.",
    "One folder per app with that app's pages; 403.html for forbidden access.",
])
H2("13.2 Design system")
P("The look was inspired by four reference sites and implemented in "
  "<font face='Courier'>static/css/base.css</font> on top of Bootstrap's dark theme:")
table(["Reference", "What was borrowed"], [
    ["library.jjangik.kr", "Warm night-library palette (#0b0a09 background, #f1ece2 text); numbered pastel "
     "book spines on a shelf; 'The shelf / A list' view switch"],
    ["crl-2026.webflow.io/library", "Numbered index list with hairline rows; tight grotesk typography"],
    ["floema.com", "Pill buttons; numbered sections (01-04); counts in parentheses, e.g. (24)"],
    ["santionispirits.com", "Large condensed uppercase display headings; small tracked uppercase labels"],
], [4.4, 12.0])
P("Template filters in <font face='Courier'>catalog_extras.py</font> give each book a stable spine colour "
  "(by category, so subjects group visually) and height (by id). Fully borrowed books show as faded spines.")
image("home-shelf.png", "Figure 4 — Home page: hero heading and the shelf of books.", 12.5)
image("catalog-list.png", "Figure 5 — Catalog in list view: numbered index with available / total copies.", 12.5)
image("book-detail.png", "Figure 6 — Book detail page with live availability.", 15)
image("dashboard.png", "Figure 7 — Librarian dashboard.", 12.5)
image("member-loans.png", "Figure 8 — Member view: own active loans, partial return and overdue flag.", 12.5)

# ---------------------------------------------------------------- 14
H1("14. URL reference")
table(["URL", "Name", "Method", "Access"], [
    ["/", "common:home", "GET", "Public"],
    ["/health/", "common:health", "GET", "Public"],
    ["/accounts/login/", "accounts:login", "GET, POST", "Public"],
    ["/accounts/logout/", "accounts:logout", "POST", "Logged in"],
    ["/accounts/password/", "accounts:password_change", "GET, POST", "Logged in"],
    ["/catalog/", "catalog:search", "GET", "Public"],
    ["/catalog/books/&lt;id&gt;/", "catalog:detail", "GET", "Public"],
    ["/catalog/manage/", "catalog:manage", "GET", "Librarian"],
    ["/catalog/manage/add/", "catalog:add", "GET, POST", "Librarian"],
    ["/catalog/manage/&lt;id&gt;/edit/", "catalog:edit", "GET, POST", "Librarian"],
    ["/catalog/manage/&lt;id&gt;/remove/", "catalog:confirm_remove", "GET", "Librarian"],
    ["/catalog/manage/&lt;id&gt;/remove/confirm/", "catalog:remove", "POST", "Librarian"],
    ["/membership/apply/", "membership:apply", "GET, POST", "Public"],
    ["/membership/apply/done/", "membership:apply_done", "GET", "Public"],
    ["/membership/requests/", "membership:request_list", "GET", "Librarian"],
    ["/membership/requests/&lt;id&gt;/", "membership:request_detail", "GET, POST", "Librarian"],
    ["/membership/requests/&lt;id&gt;/reject/", "membership:reject", "POST", "Librarian"],
    ["/membership/members/", "membership:member_list", "GET", "Librarian"],
    ["/membership/members/&lt;id&gt;/", "membership:member_detail", "GET, POST", "Librarian"],
    ["/membership/members/&lt;id&gt;/deactivate/", "membership:deactivate", "POST", "Librarian"],
    ["/membership/members/&lt;id&gt;/reactivate/", "membership:reactivate", "POST", "Librarian"],
    ["/dashboard/", "dashboard:index", "GET", "Librarian"],
    ["/circulation/", "circulation:loan_list", "GET", "Librarian"],
    ["/circulation/borrow/", "circulation:borrow_select_member", "GET", "Librarian"],
    ["/circulation/borrow/&lt;member_id&gt;/", "circulation:borrow", "GET, POST", "Librarian"],
    ["/circulation/loans/&lt;id&gt;/", "circulation:loan_detail", "GET", "Librarian"],
    ["/circulation/loans/&lt;id&gt;/return/", "circulation:return", "GET, POST", "Librarian"],
    ["/my/loans/", "circulation:my_loans", "GET", "Member"],
    ["/my/history/", "circulation:my_history", "GET", "Member"],
    ["/admin/", "admin:index", "GET", "Superuser"],
], [6.0, 5.4, 2.2, 2.8], code_cols=(0, 1))

# ---------------------------------------------------------------- 15
H1("15. Testing")
P("Run <font face='Courier'>pytest</font> from the project root. pytest-django creates a fresh test database "
  "for every run, so tests never touch db.sqlite3. Shared fixtures in "
  "<font face='Courier'>tests/conftest.py</font> create a librarian, members (through the real approval "
  "service), books and logged-in clients.")
table(["File", "Tests", "Covers"], [
    ["test_catalog.py", "9", "AC-01 search, FR-03 availability, availability formula, add/update, ISBN "
     "uniqueness, BR-06, BR-14, history retention, removal"],
    ["test_membership.py", "9", "AC-02, AC-03, AC-04, BR-10, duplicates, FR-14, FR-15 (borrowing and login "
     "blocked), re-approval error"],
    ["test_circulation.py", "10", "AC-05 to AC-11, AC-13, member limit freed by returns, foreign items, "
     "repeat return, derived overdue"],
    ["test_access.py", "18", "AC-12 for 7 librarian pages (anonymous and member), BR-03, member pages, "
     "NFR-02 hashing, role redirects"],
    ["test_dashboard.py", "1", "FR-34 to FR-38 numbers"],
    ["test_pages_render.py", "2", "Every page renders with data for visitor, librarian, member"],
    ["test_health.py", "2", "Health endpoint and home page"],
], [3.8, 1.4, 11.2], code_cols=(0,))
H2("15.1 Acceptance criteria coverage")
table(["AC", "Criterion", "Test"], [
    ["AC-01", "Visitor searches and sees matching books", "test_ac01_visitor_searches_by_title_author_isbn_and_category"],
    ["AC-02", "Visitor submits a membership request", "test_ac02_visitor_submits_request_stored_as_pending"],
    ["AC-03", "Pending request does not permit borrowing", "test_ac03_pending_request_does_not_permit_borrowing"],
    ["AC-04", "Librarian approves a pending request", "test_ac04_librarian_approves_request_creating_member_and_account"],
    ["AC-05/06/07", "Borrow for active member; 14-day due; stock drops", "test_ac05_ac06_ac07_librarian_borrows_multiple_books"],
    ["AC-08", "Borrowing above stock rejected", "test_ac08_borrowing_more_than_available_is_rejected"],
    ["AC-09", "Stock rises after return", "test_ac09_partial_then_full_return_updates_stock_and_status"],
    ["AC-10", "Cannot return more than outstanding", "test_ac10_cannot_return_more_than_outstanding"],
    ["AC-11", "Member views own history", "test_ac11_member_views_only_own_loans_and_history"],
    ["AC-12", "Unauthorized users blocked", "test_ac12_anonymous_redirected_to_login, test_ac12_member_cannot_..."],
    ["AC-13", "Five-copy limit enforced", "test_ac13_five_copy_limit_across_transactions"],
], [2.2, 5.6, 8.6], code_cols=(2,))
H2("15.2 Example test")
code("tests/test_circulation.py", "test_ac13_five_copy_limit_across_transactions")
H2("15.3 End-to-end walkthrough")
P("Beyond the unit tests, a scripted walkthrough was run against the live development server over HTTP, "
  "submitting real forms as a visitor, a librarian and several members: 51 checks covering search, "
  "membership requests, approval and rejection, catalog maintenance, borrowing (limit, stock, inactive "
  "member), partial and full returns, member management, overdue filtering, access control and password "
  "change. It found one feedback bug (re-approving an already-processed request showed no message), which "
  "was fixed and covered by a regression test.")

# ---------------------------------------------------------------- 16
H1("16. Demo data (seed_demo)")
P("<font face='Courier'>python manage.py seed_demo --reset</font> rebuilds a dataset that exercises every "
  "state in the system. Records are created through the services, so all rules apply; afterwards only dates "
  "are shifted into the past to simulate old loans, returns and overdue items.")
table(["Data", "Purpose"], [
    ["24 books in 9 categories", "Search, categories, shelf colours; two books with every copy on loan"],
    ["2 librarians (librarian, mona)", "'processed by' and 'reviewed by' show different staff"],
    ["sara", "Overdue loan (borrowed 20 days ago), partially returned loan, returned history"],
    ["omar", "Exactly 5 copies outstanding across two loans; one overdue"],
    ["laila", "Only returned loans: history without current loans"],
    ["nour", "New active member with nothing borrowed"],
    ["youssef", "Returned his loan, then deactivated"],
    ["3 pending + 1 rejected request", "Approval queue and BR-10"],
], [5.2, 11.2])

# ---------------------------------------------------------------- 17
H1("17. Requirements traceability")
fr = [
    ("FR-01", "Search the catalog", "catalog.views.search, selectors.search_books"),
    ("FR-02", "Search by title, author, ISBN, category", "selectors.search_books (Q filters + category)"),
    ("FR-03", "Book details and availability", "catalog.views.detail, books_with_availability"),
    ("FR-04", "Add books", "catalog.views.add, services.add_book"),
    ("FR-05", "Update book information", "catalog.views.edit, services.update_book"),
    ("FR-06", "Remove books when rules allow", "services.remove_book (BR-14)"),
    ("FR-07", "Update quantities", "services.update_book (BR-06 check)"),
    ("FR-08", "Show total and available quantities", "catalog templates; annotate_book_outstanding"),
    ("FR-09", "Visitors submit membership requests", "membership.views.apply, services.submit_request"),
    ("FR-10", "Store requests as Pending", "MembershipRequest.status default PENDING"),
    ("FR-11", "Librarians view pending requests", "views.request_list, selectors.pending_requests"),
    ("FR-12", "Approve or reject", "services.approve_request / reject_request"),
    ("FR-13", "Activate membership after approval", "approve_request creates ACTIVE Member + login"),
    ("FR-14", "View/update member information", "views.member_detail, services.update_member"),
    ("FR-15", "Deactivate memberships", "services.deactivate_member"),
    ("FR-16", "Initiate borrowing for approved members", "views.borrow_select_member, views.borrow"),
    ("FR-17", "Select books and quantities", "BorrowFormSet"),
    ("FR-18", "Check stock before confirming", "borrow_books stock check"),
    ("FR-19", "Record member, books, quantities, dates", "BorrowingTransaction + BorrowingItem"),
    ("FR-20", "Due date = borrowing date + 14 days", "LOAN_PERIOD_DAYS"),
    ("FR-21", "Update available quantity after borrowing", "Derived availability"),
    ("FR-22", "Prevent borrowing above stock", "borrow_books (BR-05)"),
    ("FR-23", "Full or partial returns", "services.process_return, ReturnForm"),
    ("FR-24", "Identify the transaction being returned", "/circulation/loans/<id>/return/; item ownership check"),
    ("FR-25", "Record returned quantities and dates", "ReturnTransaction + ReturnItem"),
    ("FR-26", "Update available quantity after returns", "Derived availability"),
    ("FR-27", "Update loan status after full return", "process_return sets RETURNED"),
    ("FR-28", "Retain historical records", "PROTECT FKs; books with history kept"),
    ("FR-29", "Member authentication", "accounts.views.LoginView"),
    ("FR-30", "Members view active loans", "circulation.views.my_loans"),
    ("FR-31", "Display due dates to members", "my_loans / loan_table.html"),
    ("FR-32", "Members view borrowing history", "circulation.views.my_history"),
    ("FR-33", "Librarian authentication", "LoginView + librarian_required"),
    ("FR-34", "Basic librarian dashboard", "dashboard.views.index"),
    ("FR-35", "Total books and available quantities", "dashboard_summary"),
    ("FR-36", "Active borrowing transactions", "open_transactions"),
    ("FR-37", "Registered members and pending requests", "dashboard_summary"),
    ("FR-38", "Overdue transactions", "overdue_transactions"),
    ("FR-39", "Max five outstanding copies", "MAX_OUTSTANDING_COPIES in borrow_books"),
]
table(["ID", "Requirement", "Implementation"], [[a, b, escape(c)] for a, b, c in fr], [1.6, 6.4, 8.4])
H2("17.1 Non-functional requirements")
table(["ID", "Requirement", "Implementation"], [
    ["NFR-01", "Only authenticated librarians manage", "librarian_required"],
    ["NFR-02", "Secure password hashing", "Django PBKDF2 hashing + validators"],
    ["NFR-03", "Members access only their own data", "request.user.member in member views"],
    ["NFR-04", "No negative stock", "Derived availability, service checks, CHECK constraint"],
    ["NFR-05", "Transactional consistency", "transaction.atomic + select_for_update"],
    ["NFR-06", "Records persist in a database", "SQLite / PostgreSQL via Django ORM"],
    ["NFR-07", "Routes, logic, data access, validation separated", "urls/views, services, selectors/models, forms"],
    ["NFR-08", "Usable interface with validation", "Forms with inline errors, flash messages, confirmations"],
    ["NFR-09", "Reasonable response times", "Subquery annotations, prefetching, indexes on searched fields"],
    ["NFR-10", "Backup and restoration", "SQLite file copy or pg_dump; python manage.py dumpdata/loaddata"],
    ["NFR-11", "Modern desktop browsers", "Bootstrap 5 + standard CSS"],
], [1.8, 6.0, 8.6])
H2("17.2 Use cases")
table(["Use case", "Main code"], [
    ["UC-01 Search and Browse Books", "catalog.views.search / detail"],
    ["UC-02 Maintain Book Catalog", "catalog.views.manage / add / edit / remove, catalog.services"],
    ["UC-03 Submit Membership Request", "membership.views.apply, services.submit_request"],
    ["UC-04 Process Membership Request", "membership.views.request_detail / reject, approve_request / reject_request"],
    ["UC-05 Manage Members", "membership.views.member_list / member_detail / deactivate / reactivate"],
    ["UC-06 Manage Circulation", "circulation.views.borrow / process_return, circulation.services"],
    ["UC-07 View Borrowing Information", "circulation.views.my_loans / my_history"],
    ["UC-08 View Library Dashboard", "dashboard.views.index, dashboard.selectors"],
], [6.0, 10.4])

# ---------------------------------------------------------------- 18
H1("18. Design decisions and deviations")
P("The <b>LMS Final Report</b> (<font face='Courier'>LMS_Final_Report.pdf</font>) is the final statement of "
  "the system: user stories, requirements, rules, use cases with sequence diagrams, the class and "
  "relational design, and the verification record. Where its wording differs from the handoff draft "
  "(for example BR-14 on book removal), the final report applies and the code follows it.")
table(["Decision", "Reason"], [
    ["Django instead of FastAPI + SQLAlchemy + Alembic",
     "Owner's choice; Django supplies the same layers (views, ORM, migrations, forms) in one framework. "
     "Architecture, rules and schema are unchanged."],
    ["SQLite by default, PostgreSQL optional", "Runs on any laptop with no setup (handoff: local execution "
     "is enough); DATABASE_URL switches to PostgreSQL."],
    ["Credentials created at approval (handoff 14.2 option)", "Simple, no email infrastructure; librarian "
     "hands over a temporary password; member can change it."],
    ["Nine-table design with return tables", "Keeps every partial return event and date (handoff 14)."],
    ["Books with borrowing history cannot be removed", "BR-14 as worded in the final report; it defines when "
     "FR-06 allows removal and keeps the history FR-28 requires."],
    ["Deactivation also disables login", "UC-07 requires an active account to view borrowing information."],
    ["Members borrow only at the desk", "BR-03 and section 2.1: only librarians process borrowing; "
     "reservations are out of scope."],
    ["Overdue derived, not stored", "Handoff 14.1; avoids a nightly job and stale flags."],
], [5.6, 10.8])

H1("19. Limitations and possible extensions")
bullets([
    "No online borrowing or reservations (by design). A 'request to borrow' queue could be added as new scope.",
    "Books have only the handoff fields (title, author, ISBN, category, quantity); description, year or "
    "cover image would require a schema change.",
    "No email notifications (out of scope); due-date reminders could be added later.",
    "The interface loads fonts and Bootstrap from CDNs; for an offline demo they can be vendored into static/.",
    "SQLite serialises writes; for many simultaneous librarians use PostgreSQL.",
])

H1("Appendix A — Glossary")
table(["Term", "Meaning"], [
    ["Outstanding copies", "Copies borrowed and not yet returned"],
    ["Available quantity", "Total copies minus outstanding copies"],
    ["Borrowing transaction (loan)", "One borrowing event for one member, possibly several books"],
    ["Partial return", "Returning some, but not all, outstanding copies of a loan"],
    ["Service layer", "Functions in services.py that enforce business rules"],
    ["Selector", "Read-only query function in selectors.py"],
    ["Migration", "Versioned script that creates or alters tables"],
    ["CSRF", "Cross-site request forgery; blocked by a per-session token in every form"],
    ["select_for_update", "SQL row lock held until the transaction ends"],
    ["PRG", "Post/Redirect/Get: redirect after a successful POST to avoid resubmission"],
], [5.0, 11.4])


def build():
    doc = GuideDoc(str(OUT))
    doc.multiBuild(story)
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
