
import streamlit as st
import pandas as pd
import json
import difflib
from io import BytesIO
from docx import Document
from pypdf import PdfReader


# =========================================================
# FILE READING FUNCTIONS
# =========================================================

def read_csv_file(uploaded_file):
    file_bytes = uploaded_file.getvalue()

    for encoding in ["utf-8", "utf-8-sig", "latin-1"]:
        try:
            return pd.read_csv(BytesIO(file_bytes), encoding=encoding)
        except Exception:
            continue

    raise ValueError("Could not read this CSV file.")


def read_excel_file(uploaded_file, sheet_name):
    file_bytes = uploaded_file.getvalue()
    return pd.read_excel(
        BytesIO(file_bytes),
        sheet_name=sheet_name
    )


def read_word_file(uploaded_file):
    document = Document(BytesIO(uploaded_file.getvalue()))

    content = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            content.append(text)

    for table_number, table in enumerate(document.tables, start=1):
        content.append(f"[Table {table_number}]")

        for row in table.rows:
            row_text = " | ".join(
                cell.text.strip() for cell in row.cells
            )
            content.append(row_text)

    return content


def read_json_file(uploaded_file):
    return json.loads(
        uploaded_file.getvalue().decode("utf-8-sig")
    )


def read_pdf_file(uploaded_file):
    reader = PdfReader(BytesIO(uploaded_file.getvalue()))

    content = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        for line in text.splitlines():
            line = line.strip()

            if line:
                content.append(
                    f"Page {page_number}: {line}"
                )

    return content


# =========================================================
# COMMON COMPARISON FUNCTIONS
# =========================================================

def safe_value(value):
    if pd.isna(value):
        return ""

    return str(value)


def compare_tables(old_df, new_df, key_column=None):
    old_df = old_df.copy()
    new_df = new_df.copy()

    old_df.columns = old_df.columns.astype(str)
    new_df.columns = new_df.columns.astype(str)

    all_columns = list(
        dict.fromkeys(
            list(old_df.columns) + list(new_df.columns)
        )
    )

    old_df = old_df.reindex(columns=all_columns)
    new_df = new_df.reindex(columns=all_columns)

    old_records = old_df.to_dict(orient="records")
    new_records = new_df.to_dict(orient="records")

    def prepare_records(records):
        prepared = {}

        occurrences = {}

        for index, record in enumerate(records):
            clean_record = {
                column: safe_value(record.get(column, ""))
                for column in all_columns
            }

            if key_column:
                key_value = clean_record.get(key_column, "")
                occurrences[key_value] = (
                    occurrences.get(key_value, 0) + 1
                )

                identifier = (
                    key_value,
                    occurrences[key_value]
                )
            else:
                identifier = index

            prepared[identifier] = clean_record

        return prepared

    old_data = prepare_records(old_records)
    new_data = prepare_records(new_records)

    all_ids = list(
        dict.fromkeys(
            list(old_data.keys()) + list(new_data.keys())
        )
    )

    results = []

    for identifier in all_ids:
        before = old_data.get(identifier)
        after = new_data.get(identifier)

        if before is None:
            status = "Added"
            changed_columns = list(all_columns)

        elif after is None:
            status = "Removed"
            changed_columns = list(all_columns)

        else:
            changed_columns = [
                column
                for column in all_columns
                if before.get(column, "") != after.get(column, "")
            ]

            status = (
                "Changed" if changed_columns else "Unchanged"
            )

        results.append({
            "Record": str(identifier),
            "Status": status,
            "Changed Columns": ", ".join(changed_columns),
            "Before": json.dumps(before, ensure_ascii=False)
                      if before is not None else "",
            "After": json.dumps(after, ensure_ascii=False)
                     if after is not None else ""
        })

    return pd.DataFrame(results)


def flatten_json(data, prefix=""):
    flattened = {}

    if isinstance(data, dict):
        for key, value in data.items():
            new_key = f"{prefix}.{key}" if prefix else str(key)

            flattened.update(
                flatten_json(value, new_key)
            )

    elif isinstance(data, list):
        for index, value in enumerate(data):
            new_key = f"{prefix}[{index}]"

            flattened.update(
                flatten_json(value, new_key)
            )

    else:
        flattened[prefix or "$"] = data

    return flattened


def compare_json(old_json, new_json):
    old_data = flatten_json(old_json)
    new_data = flatten_json(new_json)

    all_paths = list(
        dict.fromkeys(
            list(old_data.keys()) + list(new_data.keys())
        )
    )

    results = []

    for path in all_paths:
        before = old_data.get(path)
        after = new_data.get(path)

        if path not in old_data:
            status = "Added"

        elif path not in new_data:
            status = "Removed"

        elif before != after:
            status = "Changed"

        else:
            status = "Unchanged"

        results.append({
            "JSON Path": path,
            "Status": status,
            "Before": json.dumps(before, ensure_ascii=False),
            "After": json.dumps(after, ensure_ascii=False)
        })

    return pd.DataFrame(results)


def compare_text(old_lines, new_lines):
    matcher = difflib.SequenceMatcher(
        None,
        old_lines,
        new_lines
    )

    results = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():

        old_part = old_lines[i1:i2]
        new_part = new_lines[j1:j2]

        if tag == "equal":
            for old_line, new_line in zip(old_part, new_part):
                results.append({
                    "Status": "Unchanged",
                    "Before": old_line,
                    "After": new_line
                })

        elif tag == "replace":
            paired_count = min(
                len(old_part),
                len(new_part)
            )

            for index in range(paired_count):
                results.append({
                    "Status": "Changed",
                    "Before": old_part[index],
                    "After": new_part[index]
                })

            for line in old_part[paired_count:]:
                results.append({
                    "Status": "Removed",
                    "Before": line,
                    "After": ""
                })

            for line in new_part[paired_count:]:
                results.append({
                    "Status": "Added",
                    "Before": "",
                    "After": line
                })

        elif tag == "delete":
            for line in old_part:
                results.append({
                    "Status": "Removed",
                    "Before": line,
                    "After": ""
                })

        elif tag == "insert":
            for line in new_part:
                results.append({
                    "Status": "Added",
                    "Before": "",
                    "After": line
                })

    return pd.DataFrame(results)


# =========================================================
# REPORT SUMMARY
# =========================================================

def show_comparison_results(results, title):
    if results.empty:
        st.info("No comparison results were found.")
        return

    counts = results["Status"].value_counts()

    added = counts.get("Added", 0)
    removed = counts.get("Removed", 0)
    changed = counts.get("Changed", 0)
    unchanged = counts.get("Unchanged", 0)

    st.markdown(f"### {title}")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Added", added)
    col2.metric("Removed", removed)
    col3.metric("Changed", changed)
    col4.metric("Unchanged", unchanged)

    st.divider()

    filter_options = [
        "All",
        "Added",
        "Removed",
        "Changed",
        "Unchanged"
    ]

    selected_filter = st.selectbox(
        "Filter comparison results",
        filter_options,
        key="comparison_filter"
    )

    if selected_filter == "All":
        displayed_results = results
    else:
        displayed_results = results[
            results["Status"] == selected_filter
        ]

    st.dataframe(
        displayed_results,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    csv_report = results.to_csv(index=False).encode("utf-8-sig")

    st.download_button(
        "Download CSV Comparison Report",
        data=csv_report,
        file_name="Dataset_Doctor_Comparison_Report.csv",
        mime="text/csv",
        use_container_width=True
    )

    text_report = results.to_string(index=False)

    st.download_button(
        "Download TXT Comparison Report",
        data=text_report,
        file_name="Dataset_Doctor_Comparison_Report.txt",
        mime="text/plain",
        use_container_width=True
    )


# =========================================================
# MAIN FILE COMPARISON PAGE
# =========================================================

def render_file_comparison():

    st.title("🔍 File Comparison")

    st.write(
        "Compare two files and identify added, removed, "
        "changed and unchanged content."
    )

    st.info(
        "Your original files are never modified. "
        "Comparison is performed using temporary in-memory data."
    )

    file_type = st.selectbox(
        "Select file type",
        [
            "CSV",
            "Excel",
            "Word",
            "JSON",
            "PDF"
        ]
    )

    st.divider()

    col1, col2 = st.columns(2)

    allowed_extensions = {
        "CSV": ["csv"],
        "Excel": ["xlsx", "xls"],
        "Word": ["docx"],
        "JSON": ["json"],
        "PDF": ["pdf"]
    }

    with col1:
        st.subheader("📁 Original File")

        old_file = st.file_uploader(
            "Upload original file",
            type=allowed_extensions[file_type],
            key="comparison_old_file"
        )

    with col2:
        st.subheader("📁 Updated File")

        new_file = st.file_uploader(
            "Upload updated file",
            type=allowed_extensions[file_type],
            key="comparison_new_file"
        )

    if not old_file or not new_file:
        st.warning(
            "Please upload both the original and updated files."
        )
        return

    if old_file.name == new_file.name:
        st.caption(
            "Both uploads have the same filename. "
            "Make sure they contain the versions you want to compare."
        )

    # -----------------------------------------------------
    # CSV AND EXCEL COMPARISON
    # -----------------------------------------------------

    if file_type in ["CSV", "Excel"]:

        old_sheet = None
        new_sheet = None

        if file_type == "Excel":
            try:
                old_excel = pd.ExcelFile(
                    BytesIO(old_file.getvalue())
                )

                new_excel = pd.ExcelFile(
                    BytesIO(new_file.getvalue())
                )

                sheet_col1, sheet_col2 = st.columns(2)

                with sheet_col1:
                    old_sheet = st.selectbox(
                        "Original workbook worksheet",
                        old_excel.sheet_names,
                        key="old_excel_sheet"
                    )

                with sheet_col2:
                    new_sheet = st.selectbox(
                        "Updated workbook worksheet",
                        new_excel.sheet_names,
                        key="new_excel_sheet"
                    )

            except Exception as error:
                st.error(f"Could not read Excel workbook: {error}")
                return

        try:
            if file_type == "CSV":
                old_df = read_csv_file(old_file)
                new_df = read_csv_file(new_file)

            else:
                old_df = read_excel_file(
                    old_file,
                    old_sheet
                )

                new_df = read_excel_file(
                    new_file,
                    new_sheet
                )

        except Exception as error:
            st.error(f"Could not read the files: {error}")
            return

        st.subheader("Comparison Settings")

        common_columns = [
            column
            for column in old_df.columns
            if column in new_df.columns
        ]

        key_options = ["Compare by row position"] + [
            str(column) for column in common_columns
        ]

        selected_key = st.selectbox(
            "How should records be matched?",
            key_options,
            help=(
                "Choose a unique ID column if possible. "
                "Otherwise, records are matched by row position."
            )
        )

        key_column = (
            None
            if selected_key == "Compare by row position"
            else selected_key
        )

        st.caption(
            f"Original file: {len(old_df)} rows | "
            f"Updated file: {len(new_df)} rows"
        )

        if st.button(
            "🚀 Compare Files",
            type="primary",
            use_container_width=True
        ):
            results = compare_tables(
                old_df,
                new_df,
                key_column
            )

            st.session_state["file_comparison_results"] = results
            st.session_state["file_comparison_title"] = (
                f"{file_type} Comparison Results"
            )

    # -----------------------------------------------------
    # JSON COMPARISON
    # -----------------------------------------------------

    elif file_type == "JSON":

        try:
            old_json = read_json_file(old_file)
            new_json = read_json_file(new_file)

        except Exception as error:
            st.error(f"Invalid JSON file: {error}")
            return

        with st.expander("Preview original JSON"):
            st.json(old_json)

        with st.expander("Preview updated JSON"):
            st.json(new_json)

        if st.button(
            "🚀 Compare Files",
            type="primary",
            use_container_width=True
        ):
            results = compare_json(
                old_json,
                new_json
            )

            st.session_state["file_comparison_results"] = results
            st.session_state["file_comparison_title"] = (
                "JSON Comparison Results"
            )

    # -----------------------------------------------------
    # WORD COMPARISON
    # -----------------------------------------------------

    elif file_type == "Word":

        try:
            old_lines = read_word_file(old_file)
            new_lines = read_word_file(new_file)

        except Exception as error:
            st.error(f"Could not read Word documents: {error}")
            return

        st.caption(
            f"Original content lines: {len(old_lines)} | "
            f"Updated content lines: {len(new_lines)}"
        )

        st.caption(
            "This comparison reads paragraphs and table text. "
            "It does not compare formatting, images, headers or footers."
        )

        if st.button(
            "🚀 Compare Files",
            type="primary",
            use_container_width=True
        ):
            results = compare_text(
                old_lines,
                new_lines
            )

            st.session_state["file_comparison_results"] = results
            st.session_state["file_comparison_title"] = (
                "Word Comparison Results"
            )

    # -----------------------------------------------------
    # PDF COMPARISON
    # -----------------------------------------------------

    elif file_type == "PDF":

        try:
            old_lines = read_pdf_file(old_file)
            new_lines = read_pdf_file(new_file)

        except Exception as error:
            st.error(f"Could not read PDF documents: {error}")
            return

        st.caption(
            f"Original extracted lines: {len(old_lines)} | "
            f"Updated extracted lines: {len(new_lines)}"
        )

        st.caption(
            "PDF comparison uses extractable text only. "
            "Scanned or image-only PDFs require OCR. "
            "Page labels are included in the comparison."
        )

        if not old_lines or not new_lines:
            st.warning(
                "One or both PDFs contain no extractable text. "
                "They may be scanned or image-only documents."
            )

        if st.button(
            "🚀 Compare Files",
            type="primary",
            use_container_width=True
        ):
            results = compare_text(
                old_lines,
                new_lines
            )

            st.session_state["file_comparison_results"] = results
            st.session_state["file_comparison_title"] = (
                "PDF Comparison Results"
            )

    # -----------------------------------------------------
    # DISPLAY RESULTS
    # -----------------------------------------------------

    if "file_comparison_results" in st.session_state:

        st.divider()

        show_comparison_results(
            st.session_state["file_comparison_results"],
            st.session_state.get(
                "file_comparison_title",
                "Comparison Results"
            )
        )

        if st.button(
            "Clear Comparison Results",
            use_container_width=True
        ):
            del st.session_state["file_comparison_results"]

            if "file_comparison_title" in st.session_state:
                del st.session_state["file_comparison_title"]

            st.rerun()
