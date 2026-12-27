import xlsxwriter
from xlsxwriter.utility import xl_col_to_name
from python_calamine import CalamineWorkbook
from layouts import STYLES, financial_rows
from source import MARK


def sheets(c, x):
    years = [str(y["year"]) for y in c["years"]]
    inc, bs = financial_rows(c, x)
    yield "financials", "Annual financials", ["Year ended Dec 31"] + years, inc + bs, {
        1,
        2,
        3,
    }, set()
    yield "employees", "Employee pay", [
        "Employee ID",
        "Employee",
        "Role",
        "Years here",
        "Annual pay",
    ], [
        [e[k] for k in ["id", "name", "job", "yearsHere", "annualPay"]]
        for e in c["staff"]["employees"]
    ], {
        4
    }, {
        4
    }
    yield "equipment", "Machines and vehicles", [
        "Asset group",
        "Equipment",
        "Maker",
        "Model",
        "Year",
        "Units",
        "New price each",
        "Book value",
        "Quick sale",
    ], [
        [
            e[k]
            for k in [
                "id",
                "name",
                "maker",
                "model",
                "year",
                "count",
                "newPriceEach",
                "valueNow",
                "quickSaleValue",
            ]
        ]
        for e in c["machines"]
    ], {
        6,
        7,
        8,
    }, {
        5,
        7,
        8,
    }
    if c["stock"]:
        yield "stock", "Stock", ["Inventory item", "Carrying value"], [
            [s["what"], s["value"]] for s in c["stock"]
        ], {1}, {1}
    for group in ["customers", "suppliers"]:
        party = c[group] + (x["outsideSuppliers"] if group == "suppliers" else [])
        yield group, group.title(), [
            "Company ID",
            "Name",
            "Goods or services",
            "Terms",
            "Annual amount",
            "Unpaid",
        ], [
            [
                p[k]
                for k in [
                    "companyId",
                    "name",
                    "supplies",
                    "terms",
                    "annualAmount",
                    "outstanding",
                ]
            ]
            for p in party
        ], {
            4,
            5,
        }, {
            4,
            5,
        }


def workbook(path, c, x, data, test=False):
    key, title, header, rows, cash, sums = data
    ink, accent, pale = ["#" + v for v in STYLES[x["design"] - 1]]
    width = len(header)
    last = xl_col_to_name(width)
    if sums:
        rows = rows + [
            ["Total"]
            + [
                sum(row[j] for row in rows) if j in sums else ""
                for j in range(1, width)
            ]
        ]
    note = "Amounts in USD    /    " + c["asOf"] + "    /    " + c["id"]
    if key == "financials":
        note += "    /    2023 and 2024 balance sheets estimated"
    if key == "customers":
        note += "    /    Trade accounts only"
    if key == "suppliers":
        note += "    /    Includes allocated outside purchases"
    if not test:
        with xlsxwriter.Workbook(
            path, {"strings_to_urls": False, "constant_memory": True}
        ) as book:
            book.set_properties({"title": title, "comments": MARK})
            sh = book.add_worksheet(title)
            sh.hide_gridlines(2)
            sh.set_landscape()
            sh.fit_to_pages(1, 0)
            sh.repeat_rows(0, 5)
            sh.set_margins(0.29, 0.29, 0.58, 0.52)
            sh.set_footer("&C" + MARK)
            sh.freeze_panes(6, 2)
            sh.set_tab_color(ink)
            sh.set_column(0, 0, 2)

            def fmt(**extra):
                return book.add_format(
                    {
                        "font_name": "Liberation Sans",
                        "font_size": 10,
                        "valign": "vcenter",
                        "font_color": "#152938",
                        **extra,
                    }
                )

            for j, col in enumerate(header):
                length = max(len(col), max(len(str(row[j])) for row in rows))
                sh.set_column(
                    j + 1,
                    j + 1,
                    max(
                        18 if j in cash else 10,
                        length * 1.12 + 4,
                        50 if width == 2 and j == 0 else 0,
                        25 if key == "financials" and j == 0 else 0,
                    ),
                )
            for i, value, style in [
                (
                    1,
                    c["legalName"],
                    fmt(
                        bold=True,
                        font_size=14,
                        font_color=ink,
                        bottom=1,
                        bottom_color=accent,
                    ),
                ),
                (2, title, fmt(font_color=accent, bold=True)),
                (3, MARK, fmt(font_color=ink, bg_color=pale, bold=True)),
                (4, note, fmt(font_size=9)),
            ]:
                sh.set_row(i, 24 if i == 1 else 17)
                sh.merge_range(i, 1, i, width, value, style)
            head = fmt(bg_color=ink, bold=True, font_color="#FFFFFF")
            sh.set_row(5, 21)
            sh.write_row(5, 1, header, head)
            styles = {}
            for n, row in enumerate(rows):
                total = (bool(sums) and n == len(rows) - 1) or (
                    key == "financials" and n in (3, 10, 15)
                )
                sh.set_row(n + 6, 19 if total else 16)
                for j, v in enumerate(row):
                    typ = (total, j in cash, n % 2)
                    if typ not in styles:
                        styles[typ] = fmt(
                            bg_color=(
                                pale if total else "#F3F6F8" if n % 2 else "#FFFFFF"
                            ),
                            bold=total,
                            top=1 if total else 0,
                            top_color=accent,
                            num_format=(
                                '"$"#,##0;[Red]("$"#,##0);"$"0'
                                if j in cash
                                else "General"
                            ),
                        )
                    sty = styles[typ]
                    letter = xl_col_to_name(j + 1)
                    if total and j in cash and key == "financials":
                        formula = {
                            3: f"={letter}7-{letter}8-{letter}9",
                            10: f"=SUM({letter}11:{letter}16)",
                            15: f"=SUM({letter}18:{letter}21)",
                        }[n]
                    elif total and j in sums:
                        formula = f"=SUM({letter}7:{letter}{6+n})"
                    else:
                        formula = None
                    if formula:
                        sh.write_formula(n + 6, j + 1, formula, sty, v)
                    else:
                        sh.write(n + 6, j + 1, v, sty)
            if key != "financials":
                sh.autofilter(5, 1, len(rows) + 4, width)
    with CalamineWorkbook.from_path(str(path)) as b:
        cells = b.get_sheet_by_index(0).to_python()
        assert b.sheet_names == [title] and [r[0] for r in cells[:4]] == [
            c["legalName"],
            title,
            MARK,
            note,
        ], path
        assert cells[4:] == [header] + rows, (path, cells[4:6], rows[:1])
        if sums:
            expected = {
                "employees": c["staff"]["payPerYear"],
                "customers": c["balance"]["owedByCustomers"],
                "suppliers": c["balance"]["owedToSuppliers"],
                "stock": c["balance"]["stock"],
                "equipment": c["machinesValueNow"],
            }
            assert cells[-1][7 if key == "equipment" else -1] == expected[key], path
        else:
            for j in (1, 2, 3):
                assert rows[0][j] - rows[1][j] - rows[2][j] == rows[3][j]
                assert (
                    sum(r[j] for r in rows[4:10])
                    == rows[10][j]
                    == rows[15][j]
                    == sum(r[j] for r in rows[11:15])
                )
