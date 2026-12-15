"""HTML-101 Module 6: Tables and Structured Data."""

from h import A, C, L, MOD, Q

MDN = "https://developer.mozilla.org/en-US/docs/"


def pg(title, body, extra=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>{extra}
</head>
<body>
{body}
</body>
</html>"""


BASE_STYLE = """
  <style>
    table { border-collapse: collapse; }
    th, td { border: 1px solid #555; padding: .4rem .7rem; text-align: left; }
    th { background: #e8eef7; }
    caption { font-weight: 700; text-align: left; padding: .3rem 0; }
  </style>"""

L1 = L(
    "Table Basics: Rows, Cells, Headers, Captions and Sections",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- decide when a table is the right element and when it is not,
- build a table with `table`, `tr`, `th`, `td` and `caption`,
- group rows with `thead`, `tbody` and `tfoot`,
- explain how a table is read by a screen reader.

## When to use a table

A table shows **tabular data**: information that has meaning along two dimensions, such as a timetable (days by periods) or
a price list (products by features). Tables are *not* a layout tool: in the 1990s pages were laid out with tables, which is now an
accessibility and maintenance problem; layout is a job for CSS (Flexbox and Grid, in the CSS course).

## The building blocks

| Element | Meaning |
|---|---|
| `<table>` | The whole table |
| `<caption>` | Title of the table, the first child |
| `<thead>`, `<tbody>`, `<tfoot>` | Header rows, body rows, footer rows |
| `<tr>` | One row |
| `<th>` | A header cell (bold and centred by default) |
| `<td>` | A data cell |

Rows go from top to bottom and cells from left to right; the browser works out the columns. Every row should contain the same
number of cells (unless you use spanning, next lesson).

```html
<table>
  <caption>Weekly timetable</caption>
  <thead><tr><th>Day</th><th>Period 1</th><th>Period 2</th></tr></thead>
  <tbody>
    <tr><th>Monday</th><td>Maths</td><td>Physics</td></tr>
  </tbody>
</table>
```

Note that a row's first cell may also be a `<th>`: it is the header of that row.

## How assistive technology reads a table

A screen reader announces "table with 4 rows and 3 columns, caption Weekly timetable" and, when the user moves into a cell,
speaks the header cells for that cell: "Monday, Period 2, Physics". This only works when headers are real `th` elements. That is
why you must not make a header by bolding a `td`.

## Step by step: a price list

1. Start with `<table>` and add a `<caption>` that says what the table contains.
2. Add a `<thead>` with one `<tr>` of `<th>` cells for the column titles.
3. Add a `<tbody>` with one `<tr>` per product.
4. Add a `<tfoot>` with a row that shows a total.
5. Borders are not part of HTML: add a few lines of CSS as in the example, or look at the table without styling.

## Real-world connection

Admissions tables, fee structures, result sheets and timetables in school portals are all HTML tables. Exports to
spreadsheets and accessibility audits both depend on correct `th`/`td` use.

## Key takeaways

- Use tables for tabular data only.
- Provide a `caption`, `th` cells and group rows with `thead`/`tbody`/`tfoot`.
- Every row has the same number of cells unless spanning is deliberate.
""",
    code=[
        C(
            "A fee table with caption, header, body and footer",
            pg("Fee structure", """  <h1>Fee structure</h1>
  <table id="fees">
    <caption>Annual fees by programme (in rupees)</caption>
    <thead>
      <tr><th scope="col">Programme</th><th scope="col">Tuition</th><th scope="col">Lab fee</th></tr>
    </thead>
    <tbody>
      <tr><th scope="row">Computer Science</th><td>60000</td><td>8000</td></tr>
      <tr><th scope="row">Electronics</th><td>58000</td><td>9000</td></tr>
      <tr><th scope="row">Mathematics</th><td>45000</td><td>2000</td></tr>
    </tbody>
    <tfoot>
      <tr><th scope="row">Average tuition</th><td>54333</td><td></td></tr>
    </tfoot>
  </table>""", BASE_STYLE),
            "A heading and a bordered table: the caption \"Annual fees by programme (in rupees)\" above, a shaded header row (Programme, Tuition, Lab fee), three programme rows whose first cell is shaded as a row header, and a footer row with the average tuition.",
            "In the Elements panel the browser keeps `thead`, `tbody` and `tfoot` in that order. Even if you wrote `tfoot` last, it is placed at the bottom.",
            expect=[
                "document.querySelector('#fees > caption') !== null && document.querySelector('#fees').firstElementChild.tagName === 'CAPTION'",
                "document.querySelectorAll('#fees thead th').length === 3",
                "document.querySelectorAll('#fees tbody tr').length === 3",
                "[...document.querySelectorAll('#fees tr')].every(r => r.cells.length === 3)",
                "document.querySelector('#fees tbody th').scope === 'row'",
                "getComputedStyle(document.querySelector('#fees')).borderCollapse === 'collapse'",
                "document.querySelector('#fees').rows.length === 5",
            ],
            responsive=True,
        ),
        C(
            "Reading a table with a script: totals by column",
            pg("Column totals", """  <table id="t">
    <caption>Books issued per week</caption>
    <thead><tr><th>Week</th><th>Fiction</th><th>Science</th></tr></thead>
    <tbody>
      <tr><th>1</th><td>40</td><td>25</td></tr>
      <tr><th>2</th><td>35</td><td>30</td></tr>
      <tr><th>3</th><td>50</td><td>20</td></tr>
    </tbody>
  </table>
  <p id="out"></p>
  <script>
    const rows = [...document.querySelectorAll('#t tbody tr')];
    const total = (col) => rows.reduce((sum, r) => sum + Number(r.cells[col].textContent), 0);
    document.getElementById('out').textContent = 'Fiction: ' + total(1) + ', Science: ' + total(2);
  </script>""", BASE_STYLE),
            "The table with three weeks of data and, below it, the sentence \"Fiction: 125, Science: 75\".",
            "Because the table is real structure, a script can read it by rows and cells; a layout built from `div`s would need guesswork.",
            expect=["document.getElementById('out').textContent === 'Fiction: 125, Science: 75'",
                    "document.getElementById('t').rows.length === 4"],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Using a table to position a page layout.
- Making a "header" with bold `td` cells instead of `th`.
- Leaving out the `caption`, so a screen-reader user has no title.

## Check your understanding

1. Why does a screen reader need `th` and not bold `td`?
2. Which row group holds the totals?
""",
    links=[(MDN + "Learn_web_development/Core/Structuring_content/Table_accessibility", "Table accessibility (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/table", "The table element (MDN Web Docs)")],
)

L2 = L(
    "Spanning Cells and Grouping Columns: colspan, rowspan, colgroup",
    40,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- merge cells across columns with `colspan` and across rows with `rowspan`,
- keep a table's cell count consistent when spanning,
- style whole columns with `colgroup` and `col`,
- decide when spanning makes a table harder to understand.

## colspan and rowspan

`colspan="2"` makes a cell stretch across two columns; `rowspan="3"` makes it stretch across three rows. The cells it
covers are *not written* in the rows they cover. So if a row has a `colspan="2"` cell and one normal cell it still accounts for three
columns. When the total does not match, the browser pads or misaligns the table.

```html
<tr><th colspan="2">Morning</th><th>Afternoon</th></tr>
```

Use spanning for genuine grouping, such as a heading above two sub-columns ("Marks" over "Theory" and "Practical") or a
label that applies to several rows. Avoid it when a simpler table can say the same thing, because complex tables are harder
for assistive technology to navigate.

## colgroup and col

`<colgroup>` sits directly after `caption` and contains `<col>` elements, one per column (or `span="2"` for several). Its purpose is to
let you style a whole column at once: only a few properties (background, border, width, visibility) apply to a `col`.

```html
<colgroup><col><col span="2" class="marks"></colgroup>
```

## Grouped headers need scope

When a table has headers on two levels the `scope` attribute says what a `th` describes: `scope="col"`, `scope="row"`,
`scope="colgroup"` or `scope="rowgroup"`. For truly complex tables the `headers` attribute lists the ids of the relevant
headers, but a better answer is usually to split the table into two simpler tables.

## Step by step: a results sheet

1. Create columns: Student, Theory, Practical, Total.
2. Add a first header row with "Student" spanning two rows and "Marks" spanning two columns.
3. Add a second header row with "Theory" and "Practical" only (the rowspan cell is not repeated).
4. Add data rows; check every row accounts for four columns.
5. Add a `colgroup` that gives the "Marks" columns a light background.

## Real-world connection

Exam mark sheets, shift rosters and calendars use two-level headers. Developers who generate such tables from data
check the column count programmatically, as the example does.

## Key takeaways

- `colspan` and `rowspan` merge cells; the covered cells are omitted.
- `colgroup`/`col` style columns; use `scope` to describe multi-level headers.
- If a table needs very complex spanning, consider splitting it.
""",
    code=[
        C(
            "A mark sheet with colspan, rowspan, colgroup and scope",
            pg("Mark sheet", """  <table id="m">
    <caption>Term 1 marks</caption>
    <colgroup><col><col class="marks" span="2"><col></colgroup>
    <thead>
      <tr><th rowspan="2" scope="col">Student</th><th colspan="2" scope="colgroup">Marks</th><th rowspan="2" scope="col">Total</th></tr>
      <tr><th scope="col">Theory</th><th scope="col">Practical</th></tr>
    </thead>
    <tbody>
      <tr><th scope="row">Anita</th><td>62</td><td>28</td><td>90</td></tr>
      <tr><th scope="row">Imran</th><td>55</td><td>30</td><td>85</td></tr>
    </tbody>
  </table>
  <p id="out"></p>
  <script>
    const widths = [...document.querySelectorAll('#m tr')].map(r => [...r.cells].reduce((n, c) => n + c.colSpan, 0));
    document.getElementById('out').textContent = 'Columns per row: ' + widths.join(', ');
  </script>""", BASE_STYLE + """
  <style> col.marks { background: #fff3cd; } </style>"""),
            "A table with a two-level header: \"Student\" and \"Total\" tall cells, \"Marks\" wide over \"Theory\" and \"Practical\". The two marks columns have a pale yellow background. Under the table: \"Columns per row: 4, 2, 4, 4\".",
            "The second header row has only two cells because the `rowspan` cells of the first row already cover columns 1 and 4. The script sums each row's `colSpan` values to check the width.",
            expect=[
                "document.getElementById('out').textContent === 'Columns per row: 4, 2, 4, 4'",
                "document.querySelector('#m th[rowspan]').rowSpan === 2 && document.querySelector('#m th[colspan]').colSpan === 2",
                "document.querySelector('#m colgroup').children.length === 3",
                "getComputedStyle(document.querySelector('#m col.marks')).backgroundColor !== 'rgba(0, 0, 0, 0)'",
                "document.querySelector('#m th[colspan]').scope === 'colgroup'",
            ],
            responsive=True,
        ),
    ],
    after="""
## Common mistakes

- Forgetting that a `rowspan` cell occupies the next row's space, so the next row has one cell fewer.
- Applying `font-size` to `col` (not allowed; only some properties work on columns).
- Merging cells in a table that is later sorted or filtered by a script.

## Check your understanding

1. A row has `th colspan="3"` and two `td` cells. How many columns does it occupy?
2. Which element goes directly after `caption`?
""",
    links=[(MDN + "Learn_web_development/Core/Structuring_content/Table_accessibility", "Table accessibility (MDN Web Docs)"),
           (MDN + "Web/HTML/Reference/Elements/caption", "The table caption element (MDN Web Docs)")],
)

L3 = L(
    "Accessible and Responsive Data Tables, plus Structured Data in Lists and Details",
    45,
    r"""
## Learning objectives

By the end of this lesson you will be able to:

- make wide tables usable on small screens,
- test a table's accessibility with the keyboard and developer tools,
- present optional detail with `details` and `summary`,
- choose among table, list and description list for a given dataset.

## Wide tables on small screens

A table is as wide as its content, so on a phone a table with eight columns forces horizontal scrolling of the whole page.
The standard solution is to wrap the table in a scrollable container so only the table scrolls:

```html
<div class="table-scroll" role="region" aria-labelledby="cap" tabindex="0">
  <table>...</table>
</div>
```

```css
.table-scroll { overflow-x: auto; }
```

`role="region"` with a label and `tabindex="0"` make the scroll area reachable by keyboard. Another strategy (shown in the CSS
courses) is to turn rows into stacked cards on small screens, but the underlying HTML must stay a real table.

## Accessible table checklist

- A `caption` (or an `aria-labelledby` pointing to a heading).
- `th` elements with `scope`, in `thead` and in the first column when it identifies the row.
- No empty `th` cells; use visually hidden text if a corner cell must be blank.
- No merged cells unless necessary.
- Enough contrast and padding so rows can be read.

## Choosing a structure

| Data | Best element |
|---|---|
| Rows and columns of comparable values | `table` |
| One set of related items | `ul` / `ol` |
| Term and description pairs | `dl` |
| Optional detail the reader may reveal | `details` + `summary` |

## details and summary

`<details><summary>Show the answer</summary>...</details>` is a built-in disclosure widget: the `summary` is always visible; clicking it (or
pressing Enter or Space) toggles the rest. The `open` attribute starts it expanded. It requires no JavaScript and is keyboard and screen-reader accessible.

## Step by step: the timetable page

1. Build a timetable table with a caption and `th scope` cells.
2. Wrap it in a `div` with `overflow-x:auto`, `role="region"`, an `aria-labelledby` pointing to the caption's id, and `tabindex="0"`.
3. Add a `details` element under it for "Notes about room changes".
4. Resize the window to 375px and check that only the table area scrolls.

## Real-world connection

Admission dashboards and timetables are mobile-first nowadays. Teams run accessibility checks in CI that fail
on tables without headers, so building the structure correctly from the start saves rework.

## Key takeaways

- Wrap wide tables in a scrollable, labelled region rather than letting the page scroll.
- Check headers, captions, scope and contrast; keep tables simple.
- Use `details`/`summary` for optional content, and pick the structure that fits the data.
""",
    code=[
        C(
            "A scrollable timetable with a disclosure",
            pg("Timetable", """  <h1 id="cap">Weekly timetable</h1>
  <div id="wrap" class="table-scroll" role="region" aria-labelledby="cap" tabindex="0">
    <table id="tt">
      <caption>Periods from Monday to Friday</caption>
      <thead><tr><th scope="col">Day</th><th scope="col">8:00</th><th scope="col">9:00</th><th scope="col">10:00</th><th scope="col">11:00</th><th scope="col">12:00</th><th scope="col">13:00</th><th scope="col">14:00</th></tr></thead>
      <tbody>
        <tr><th scope="row">Mon</th><td>Maths</td><td>Physics</td><td>Break</td><td>English</td><td>Lab</td><td>Lab</td><td>Sports</td></tr>
        <tr><th scope="row">Tue</th><td>Chemistry</td><td>Maths</td><td>Break</td><td>History</td><td>Art</td><td>Art</td><td>Library</td></tr>
      </tbody>
    </table>
  </div>
  <details id="notes">
    <summary>Notes about room changes</summary>
    <p>Lab sessions move to Room 4 during the exam week.</p>
  </details>""", BASE_STYLE + """
  <style> .table-scroll { overflow-x: auto; } th, td { white-space: nowrap; } </style>"""),
            "A heading and a timetable with eight columns. On a narrow window the table area scrolls sideways while the heading and the rest of the page stay in place. Below it a \"Notes about room changes\" line that expands when clicked.",
            "Press Tab: the scrollable area receives focus (a focus ring appears) so keyboard users can scroll it with the arrow keys.",
            expect=[
                "getComputedStyle(document.getElementById('wrap')).overflowX === 'auto'",
                "document.getElementById('wrap').getAttribute('role') === 'region' && document.getElementById('wrap').tabIndex === 0",
                {"js": "const w = document.getElementById('wrap'); return w.scrollWidth > w.clientWidth", "at": "mobile"},
                {"js": "return document.documentElement.scrollWidth <= window.innerWidth", "at": "mobile"},
                "const d = document.getElementById('notes'); const a = d.open; d.querySelector('summary').click(); return a === false && d.open === true",
                "[...document.querySelectorAll('#tt thead th')].every(th => th.scope === 'col')",
            ],
        ),
    ],
    after="""
## Common mistakes

- Letting the whole page scroll sideways because the table is wider than the screen.
- Using `display:block` on a table, which removes its table semantics in some browsers.
- Hiding important data inside `details` where search or print will not show it.

## Check your understanding

1. Why does the scroll wrapper need `tabindex="0"`?
2. When would a description list be better than a two-column table?
""",
    links=[(MDN + "Web/HTML/Reference/Elements/details", "The details disclosure element (MDN Web Docs)"),
           (MDN + "Learn_web_development/Core/Structuring_content/Table_accessibility", "Table accessibility (MDN Web Docs)")],
)

PRACTICE = L(
    "Practice: Building Data Tables for a School Portal (Three Levels)",
    55,
    r"""
## How to use this lesson

Build each table, test it in the browser and compare with the solution.

## Level 1 - Beginner: a bus timetable

A table with a caption, a header row (Route, Departs, Arrives) and three routes.

**Success criteria:** caption, `thead` with three `th scope=col`, three rows of three cells.

## Level 2 - Intermediate: a result sheet with footer

A table with Subject, Marks and Out of columns, four subjects and a `tfoot` row "Total" that adds up the numbers (write the totals by hand).

**Success criteria:** `thead`, `tbody`, `tfoot`; row headers with `scope="row"`.

## Level 3 - Advanced: a two-level header and a scrolling wrapper

A fee table with grouped columns ("Semester 1" over Tuition and Hostel; "Semester 2" over the same) and a wrapper that scrolls on small screens.

**Success criteria:** `colspan` groups with `scope="colgroup"`, a second header row, an accessible scroll wrapper.
""",
    code=[
        C(
            "Level 1 solution: bus timetable",
            pg("Bus timetable", """  <table id="t">
    <caption>School bus timetable</caption>
    <thead><tr><th scope="col">Route</th><th scope="col">Departs</th><th scope="col">Arrives</th></tr></thead>
    <tbody>
      <tr><td>North</td><td>7:30</td><td>8:15</td></tr>
      <tr><td>South</td><td>7:40</td><td>8:20</td></tr>
      <tr><td>East</td><td>7:50</td><td>8:30</td></tr>
    </tbody>
  </table>""", BASE_STYLE),
            "A bordered table with a caption and three route rows.",
            expect=["document.querySelector('#t caption')", "document.querySelectorAll('#t thead th[scope=col]').length === 3",
                    "[...document.querySelectorAll('#t tbody tr')].every(r => r.cells.length === 3) && document.querySelectorAll('#t tbody tr').length === 3"],
            responsive=True,
        ),
        C(
            "Level 2 solution: result sheet with footer",
            pg("Results", """  <table id="t">
    <caption>Term 2 results</caption>
    <thead><tr><th scope="col">Subject</th><th scope="col">Marks</th><th scope="col">Out of</th></tr></thead>
    <tbody>
      <tr><th scope="row">Maths</th><td>78</td><td>100</td></tr>
      <tr><th scope="row">Science</th><td>82</td><td>100</td></tr>
      <tr><th scope="row">English</th><td>69</td><td>100</td></tr>
      <tr><th scope="row">History</th><td>74</td><td>100</td></tr>
    </tbody>
    <tfoot><tr><th scope="row">Total</th><td>303</td><td>400</td></tr></tfoot>
  </table>""", BASE_STYLE),
            "A result sheet with a total row at the bottom.",
            expect=["document.querySelector('#t tfoot td').textContent === '303'",
                    "[...document.querySelectorAll('#t tbody td:nth-child(2)')].reduce((a, c) => a + Number(c.textContent), 0) === 303",
                    "[...document.querySelectorAll('#t tbody th')].every(th => th.scope === 'row')"],
            responsive=True,
        ),
        C(
            "Level 3 solution: grouped headers in a scrolling wrapper",
            pg("Fees", """  <h1 id="h">Fees by semester</h1>
  <div id="w" role="region" aria-labelledby="h" tabindex="0" style="overflow-x:auto">
    <table id="t">
      <caption>Fees in rupees</caption>
      <thead>
        <tr><th rowspan="2" scope="col">Programme</th><th colspan="2" scope="colgroup">Semester 1</th><th colspan="2" scope="colgroup">Semester 2</th></tr>
        <tr><th scope="col">Tuition</th><th scope="col">Hostel</th><th scope="col">Tuition</th><th scope="col">Hostel</th></tr>
      </thead>
      <tbody>
        <tr><th scope="row">Computer Science</th><td>30000</td><td>12000</td><td>30000</td><td>12000</td></tr>
        <tr><th scope="row">Mathematics</th><td>22500</td><td>12000</td><td>22500</td><td>12000</td></tr>
      </tbody>
    </table>
  </div>""", BASE_STYLE + "<style> th, td { white-space: nowrap; } </style>"),
            "A two-level header table that scrolls sideways on narrow screens.",
            expect=["document.querySelectorAll('#t thead th[colspan]').length === 2 && document.querySelector('#t thead th[colspan]').scope === 'colgroup'",
                    "document.querySelectorAll('#t thead tr').length === 2",
                    "document.getElementById('w').tabIndex === 0",
                    {"js": "return document.documentElement.scrollWidth <= window.innerWidth", "at": "mobile"}],
        ),
    ],
)

ASSESS = L(
    "Module 6 Quiz and Assignment",
    45,
    r"""
## About this assessment

Complete the quiz and then the assignment.
""",
    quiz=[
        Q("mcq", "Which element is a header cell?", 2, "`th` is a header cell, `td` a data cell.", options=["<td>", "<tr>", "<th>", "<thead>"]),
        Q("truefalse", "Tables are a good way to lay out a page.", False, "Tables are for tabular data; use CSS for layout."),
        Q("mcq", "Which attribute makes a cell stretch across two columns?", 0, "`colspan` spans columns, `rowspan` rows.", options=["colspan=\"2\"", "rowspan=\"2\"", "span=\"2\"", "merge=\"2\""]),
        Q("multi", "Which elements group rows of a table?", [0, 1, 3], "`thead`, `tbody` and `tfoot` group rows; `caption` is the title.", options=["<thead>", "<tbody>", "<caption>", "<tfoot>"]),
        Q("short", "Which attribute tells whether a th describes a column or a row?", "scope", "`scope=\"col\"` or `scope=\"row\"`."),
        Q("fill", "A table's title is written in a ____ element placed first inside the table.", "caption", "The `caption` element."),
        Q("output", "A row has `<th colspan=\"2\">` and one `<td>`. How many columns does it occupy?", "3", "Two from the span plus one cell."),
        Q("debug", "A wide table makes the entire page scroll sideways on phones. What is a good fix?", "Wrap it in a container with overflow-x: auto", "A scrollable region confines the scrolling to the table."),
    ],
    assignment=A(
        "Build an exam timetable page",
        "Create `exams.html` with an accessible exam timetable and supporting content.",
        ["A table with a `caption`, `thead`, `tbody` and a `tfoot`.",
         "Column headers use `th scope=\"col\"`; each row's first cell is a `th scope=\"row\"`.",
         "At least one `colspan` grouping with a second header row.",
         "At least six exam rows with date, subject, room and time.",
         "Wrap the table in a labelled, keyboard-focusable scroll region.",
         "Add a `details` element for \"Rules during exams\"."],
        [("Table structure and caption", 25), ("Headers and scope", 25), ("Spanning and consistency", 20), ("Responsive wrapper", 15), ("details and page content", 15)],
        ["Count the cells per row.", "Test at 375px width."],
        C(
            "Assignment reference solution",
            pg("Exam timetable", """  <h1 id="h">Exam timetable</h1>
  <div id="w" role="region" aria-labelledby="h" tabindex="0" style="overflow-x:auto">
    <table id="t">
      <caption>Final examinations, December</caption>
      <thead>
        <tr><th rowspan="2" scope="col">Date</th><th rowspan="2" scope="col">Subject</th><th colspan="2" scope="colgroup">Details</th></tr>
        <tr><th scope="col">Room</th><th scope="col">Time</th></tr>
      </thead>
      <tbody>
        <tr><th scope="row">2 Dec</th><td>Mathematics</td><td>A1</td><td>9:00</td></tr>
        <tr><th scope="row">3 Dec</th><td>Physics</td><td>B2</td><td>9:00</td></tr>
        <tr><th scope="row">4 Dec</th><td>Chemistry</td><td>B2</td><td>9:00</td></tr>
        <tr><th scope="row">5 Dec</th><td>English</td><td>A1</td><td>13:00</td></tr>
        <tr><th scope="row">6 Dec</th><td>Computer Science</td><td>Lab 1</td><td>13:00</td></tr>
        <tr><th scope="row">7 Dec</th><td>History</td><td>A3</td><td>9:00</td></tr>
      </tbody>
      <tfoot><tr><th scope="row" colspan="2">Total exams</th><td colspan="2">6</td></tr></tfoot>
    </table>
  </div>
  <details>
    <summary>Rules during exams</summary>
    <ul><li>Arrive 15 minutes early.</li><li>No phones in the hall.</li></ul>
  </details>""", BASE_STYLE + "<style> th, td { white-space: nowrap; } </style>"),
            "An exam timetable with grouped headers, six exam rows, a total row, a scroll wrapper and a collapsible list of rules.",
            expect=["document.querySelector('#t > caption') && document.querySelector('#t thead') && document.querySelector('#t tbody') && document.querySelector('#t tfoot')",
                    "document.querySelectorAll('#t tbody tr').length >= 6 && [...document.querySelectorAll('#t tbody tr')].every(r => r.cells.length === 4)",
                    "[...document.querySelectorAll('#t tbody tr > th')].every(th => th.scope === 'row')",
                    "document.querySelector('#t th[colspan]') !== null && document.querySelectorAll('#t thead tr').length === 2",
                    "const w = document.getElementById('w'); return w.getAttribute('role') === 'region' && w.tabIndex === 0 && getComputedStyle(w).overflowX === 'auto'",
                    "document.querySelector('details > summary') !== null",
                    {"js": "return document.documentElement.scrollWidth <= window.innerWidth", "at": "mobile"}],
        ),
    ),
)

MODULE = MOD(
    "Tables and Structured Data",
    "Table structure, spanning and column groups, accessible and responsive data tables, and details/summary.",
    [L1, L2, L3], PRACTICE, ASSESS,
)
