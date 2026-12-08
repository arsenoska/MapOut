import csv
from pathlib import Path
from collections import Counter

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = (
    ROOT / "assignments" / "04_results_and_evaluation" / "tests"
)

SYSTEM_DIR = ROOT / "evaluation" / "system" / "week10"


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def convert_value(value):
    if value is None or value == "":
        return None

    if value == "True":
        return True

    if value == "False":
        return False

    try:
        return int(value)
    except ValueError:
        pass

    try:
        return float(value)
    except ValueError:
        return value


def format_sheet(sheet):
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions

    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            "solid", fgColor="343047"
        )
        cell.alignment = Alignment(
            vertical="center", wrap_text=True
        )

    sheet.row_dimensions[1].height = 32

    for column in sheet.columns:
        width = max(
            len(str(cell.value or ""))
            for cell in column
        )

        letter = get_column_letter(column[0].column)

        sheet.column_dimensions[letter].width = min(
            max(width + 3, 14), 65
        )

    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(
                vertical="top", wrap_text=True
            )

            if cell.row % 2 == 0:
                cell.fill = PatternFill(
                    "solid", fgColor="F4F1F8"
                )

            if cell.value == "PASS":
                cell.font = Font(
                    bold=True, color="18794E"
                )

            elif cell.value in ("FAIL", "ERROR"):
                cell.font = Font(
                    bold=True, color="B42318"
                )


def add_records(workbook, name, records):
    sheet = workbook.create_sheet(name)

    if records:
        headers = list(records[0].keys())
        sheet.append(headers)

        for record in records:
            sheet.append([
                convert_value(record.get(header))
                for header in headers
            ])

        format_sheet(sheet)

    return sheet


def main():
    regression = read_csv(
        OUTPUT_DIR / "Test_Log.csv"
    )

    system = read_csv(
        SYSTEM_DIR / "system_results.csv"
    )

    review = read_csv(
        SYSTEM_DIR / "manual_review.csv"
    )

    workbook = Workbook()

    summary = workbook.active
    summary.title = "Summary"

    summary.append([
        "Component", "Total", "Passed",
        "Failed", "Errors", "Skipped"
    ])

    for component in ["dataset", "recommendation", "planning"]:
        records = [
            row for row in regression
            if row["Component"] == component
        ]

        counts = Counter(
            row["Status"] for row in records
        )

        summary.append([
            component.capitalize(),
            len(records),
            counts["PASS"],
            counts["FAIL"],
            counts["ERROR"],
            counts["SKIPPED"]
        ])

    counts = Counter(
        row["Status"] for row in regression
    )

    summary.append([
        "Total regression tests",
        len(regression),
        counts["PASS"],
        counts["FAIL"],
        counts["ERROR"],
        counts["SKIPPED"]
    ])

    summary.append([])
    summary.append([
        "System evaluation scenarios",
        len(system)
    ])

    summary.append([
        "Automatic system checks passed",
        sum(
            row["automatic_checks_passed"] == "True"
            for row in system
        )
    ])

    summary.append([
        "Expected empty itineraries",
        sum(
            row["expected_empty"] == "True"
            for row in system
        )
    ])

    summary.append([
        "Attraction review records",
        len(review)
    ])

    summary.append([
        "Review records with relevance assessment",
        sum(
            bool(row["manual_relevance"].strip())
            for row in review
        )
    ])

    format_sheet(summary)

    add_records(
        workbook, "Regression Tests", regression
    )

    add_records(
        workbook, "System Tests", system
    )

    add_records(
        workbook, "Attraction Review", review
    )

    manual_path = OUTPUT_DIR / "Manual_Test_Log.csv"

    if manual_path.exists():
        add_records(
            workbook,
            "Manual Tests",
            read_csv(manual_path)
        )

    output = OUTPUT_DIR / "Test_Log.xlsx"
    workbook.save(output)

    print("\n===== TEST LOG EXPORT =====")
    print(f"Regression tests: {len(regression)}")
    print(f"System scenarios: {len(system)}")
    print(f"Attraction review records: {len(review)}")
    print(f"Excel workbook saved to: {output}")


if __name__ == "__main__":
    main()
