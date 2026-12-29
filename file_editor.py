
import streamlit as st
import pandas as pd
import numpy as np
import hashlib
import json
import re
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape


# ==================================================
# EXCEL HELPERS
# ==================================================

def load_excel_sheets(file_bytes):
    return pd.read_excel(
        BytesIO(file_bytes),
        sheet_name=None
    )


def clean_excel_value(value):
    if pd.isna(value):
        return None

    if isinstance(value, np.generic):
        return value.item()

    return value


def create_excel_download(
    original_bytes,
    working_sheets,
    selected_sheet,
    file_extension
):
    output = BytesIO()

    if file_extension == ".xlsx":
        from openpyxl import load_workbook

        workbook = load_workbook(BytesIO(original_bytes))
        worksheet = workbook[selected_sheet]

        if worksheet.max_row > 0:
            worksheet.delete_rows(1, worksheet.max_row)

        edited_df = working_sheets[selected_sheet]

        worksheet.append(
            [str(column) for column in edited_df.columns]
        )

        for row in edited_df.itertuples(index=False, name=None):
            worksheet.append([
                clean_excel_value(value)
                for value in row
            ])

        workbook.save(output)

    else:
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            for sheet_name, dataframe in working_sheets.items():
                dataframe.to_excel(
                    writer,
                    sheet_name=str(sheet_name)[:31],
                    index=False
                )

    output.seek(0)
    return output.getvalue()


# ==================================================
# CSV HELPER
# ==================================================

def create_csv_download(dataframe):
    return dataframe.to_csv(
        index=False
    ).encode("utf-8-sig")


# ==================================================
# WORD HELPERS
# ==================================================

def load_word_document(file_bytes):
    from docx import Document

    document = Document(BytesIO(file_bytes))

    paragraphs = []

    for index, paragraph in enumerate(document.paragraphs):
        paragraphs.append({
            "Paragraph": index + 1,
            "Text": paragraph.text
        })

    tables = []

    for table in document.tables:
        rows = []

        for row in table.rows:
            rows.append([
                cell.text for cell in row.cells
            ])

        max_columns = max(
            [len(row) for row in rows],
            default=0
        )

        columns = [
            f"Column {i + 1}"
            for i in range(max_columns)
        ]

        tables.append(
            pd.DataFrame(rows, columns=columns)
        )

    return paragraphs, tables


def create_word_download(
    original_bytes,
    edited_paragraphs,
    edited_tables
):
    from docx import Document

    document = Document(BytesIO(original_bytes))

    for _, row in edited_paragraphs.iterrows():
        paragraph_index = int(row["Paragraph"]) - 1

        if paragraph_index < len(document.paragraphs):
            text = row["Text"]

            if pd.isna(text):
                text = ""

            document.paragraphs[paragraph_index].text = str(text)

    for table_index, dataframe in enumerate(edited_tables):
        if table_index >= len(document.tables):
            break

        table = document.tables[table_index]

        for row_index in range(min(len(dataframe), len(table.rows))):
            for column_index in range(
                min(len(dataframe.columns), len(table.columns))
            ):
                value = dataframe.iloc[row_index, column_index]

                if pd.isna(value):
                    value = ""

                table.cell(
                    row_index,
                    column_index
                ).text = str(value)

    output = BytesIO()
    document.save(output)
    output.seek(0)

    return output.getvalue()


# ==================================================
# PDF HELPERS
# ==================================================

def extract_pdf_text(file_bytes):
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(file_bytes))

    page_texts = []

    for page_number, page in enumerate(reader.pages, start=1):
        extracted = page.extract_text() or ""

        page_texts.append(
            f"--- PAGE {page_number} ---\n{extracted}"
        )

    return "\n\n".join(page_texts), len(reader.pages)


def create_pdf_download(text_content):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer
    )

    output = BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm
    )

    styles = getSampleStyleSheet()
    story = []

    for line in text_content.splitlines():
        clean_line = escape(line)

        if not clean_line.strip():
            story.append(Spacer(1, 5))
        else:
            story.append(
                Paragraph(clean_line, styles["BodyText"])
            )

    document.build(story)
    output.seek(0)

    return output.getvalue()


# ==================================================
# FILE FORMAT CONVERTER HELPERS
# ==================================================

def json_to_dataframe(json_text):
    data = json.loads(json_text)

    if isinstance(data, list):
        if all(isinstance(item, dict) for item in data):
            return pd.json_normalize(data)

        return pd.DataFrame({"Value": data})

    if isinstance(data, dict):
        if data and all(isinstance(v, list) for v in data.values()):
            return pd.DataFrame(data)

        return pd.json_normalize(data)

    return pd.DataFrame({"Value": [data]})


def dataframe_to_json(dataframe):
    return dataframe.to_json(
        orient="records",
        indent=4,
        force_ascii=False
    ).encode("utf-8")


def dataframe_to_excel(dataframe):
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        dataframe.to_excel(
            writer,
            sheet_name="Converted Data",
            index=False
        )

    output.seek(0)
    return output.getvalue()


def render_file_converter(
    file_extension,
    working_sheets=None,
    json_text=None
):
    st.markdown("---")
    st.subheader("🔄 File Format Converter")

    st.write(
        "Convert your CSV, Excel or JSON file "
        "into another supported format."
    )

    if file_extension not in [
        ".csv", ".xlsx", ".xls", ".json"
    ]:
        st.info(
            "Conversion is currently available for CSV, "
            "Excel and JSON files."
        )
        return

    if file_extension == ".csv":
        targets = ["Excel (.xlsx)", "JSON (.json)"]

    elif file_extension in [".xlsx", ".xls"]:
        targets = ["CSV (.csv)", "JSON (.json)"]

    else:
        targets = ["CSV (.csv)", "Excel (.xlsx)"]

    target = st.selectbox(
        "Choose the output format",
        targets,
        key=f"converter_target_{file_extension}"
    )

    dataframe = None

    if file_extension == ".json":
        try:
            dataframe = json_to_dataframe(json_text)
        except Exception as error:
            st.error(f"JSON conversion error: {error}")
            return

    else:
        if not working_sheets:
            st.warning("No worksheet data is available.")
            return

        sheet_names = list(working_sheets.keys())

        if len(sheet_names) > 1:
            selected_sheet = st.selectbox(
                "Select worksheet to convert",
                sheet_names,
                key=f"converter_sheet_{file_extension}"
            )
        else:
            selected_sheet = sheet_names[0]

        dataframe = working_sheets[selected_sheet].copy(deep=True)

    st.markdown("#### Conversion Preview")

    st.dataframe(
        dataframe.head(10),
        use_container_width=True
    )

    st.caption(
        f"Rows: {len(dataframe)} | "
        f"Columns: {len(dataframe.columns)}"
    )

    try:
        if target == "Excel (.xlsx)":
            output_data = dataframe_to_excel(dataframe)
            output_name = "converted_file.xlsx"
            mime = (
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )

        elif target == "CSV (.csv)":
            output_data = create_csv_download(dataframe)
            output_name = "converted_file.csv"
            mime = "text/csv"

        else:
            output_data = dataframe_to_json(dataframe)
            output_name = "converted_file.json"
            mime = "application/json"

        st.download_button(
            label="⬇️ Download Converted File",
            data=output_data,
            file_name=output_name,
            mime=mime,
            use_container_width=True,
            key=f"converter_download_{file_extension}"
        )

        st.success("Your converted file is ready!")

    except Exception as error:
        st.error(f"Conversion failed: {error}")


# ==================================================
# MAIN FILE EDITOR
# ==================================================

def render_file_editor():

    st.title("📝 File Editor & Correction")

    st.write(
        "Upload CSV, Excel, Word, JSON or PDF files. "
        "Edit, preview, convert and download files."
    )

    st.info(
        "Your original uploaded file is never overwritten. "
        "All changes are made in a separate working copy."
    )

    # ==================================================
    # FILE UPLOAD
    # ==================================================

    uploaded_file = st.file_uploader(
        "Upload your file",
        type=[
            "csv",
            "xlsx",
            "xls",
            "docx",
            "json",
            "pdf"
        ],
        key="file_editor_uploader"
    )

    if uploaded_file is None:
        st.markdown("### Supported Formats")

        col1, col2 = st.columns(2)
        col3, col4 = st.columns(2)
        col5 = st.columns(2)[0]

        col1.markdown("**CSV**")
        col1.caption("Edit rows and columns.")

        col2.markdown("**Excel**")
        col2.caption("Edit worksheets.")

        col3.markdown("**Word (.docx)**")
        col3.caption("Edit paragraphs and tables.")

        col4.markdown("**JSON**")
        col4.caption("Edit and validate JSON.")

        col5.markdown("**PDF**")
        col5.caption("Extract, edit and export text.")

        st.caption(
            "Scanned PDF OCR and exact original PDF layout "
            "preservation are not yet supported."
        )

        return

    # ==================================================
    # FILE INFORMATION
    # ==================================================

    original_bytes = uploaded_file.getvalue()

    file_signature = hashlib.sha256(
        original_bytes
    ).hexdigest()

    file_extension = Path(
        uploaded_file.name
    ).suffix.lower()

    # ==================================================
    # INITIALISE NEW UPLOAD
    # ==================================================

    if (
        st.session_state.get("file_editor_signature")
        != file_signature
    ):
        try:
            if file_extension == ".csv":
                try:
                    dataframe = pd.read_csv(
                        BytesIO(original_bytes),
                        encoding="utf-8-sig"
                    )
                except UnicodeDecodeError:
                    dataframe = pd.read_csv(
                        BytesIO(original_bytes),
                        encoding="latin1"
                    )

                original_sheets = {
                    "CSV Data": dataframe.copy(deep=True)
                }

                st.session_state["file_editor_original_sheets"] = {
                    name: df.copy(deep=True)
                    for name, df in original_sheets.items()
                }

                st.session_state["file_editor_working_sheets"] = {
                    name: df.copy(deep=True)
                    for name, df in original_sheets.items()
                }

            elif file_extension in [".xlsx", ".xls"]:
                original_sheets = load_excel_sheets(original_bytes)

                if not original_sheets:
                    st.error("No worksheets were found.")
                    return

                st.session_state["file_editor_original_sheets"] = {
                    name: df.copy(deep=True)
                    for name, df in original_sheets.items()
                }

                st.session_state["file_editor_working_sheets"] = {
                    name: df.copy(deep=True)
                    for name, df in original_sheets.items()
                }

            elif file_extension == ".docx":
                paragraphs, tables = load_word_document(original_bytes)

                paragraph_df = pd.DataFrame(
                    paragraphs,
                    columns=["Paragraph", "Text"]
                )

                st.session_state["word_original_paragraphs"] = (
                    paragraph_df.copy(deep=True)
                )

                st.session_state["word_working_paragraphs"] = (
                    paragraph_df.copy(deep=True)
                )

                st.session_state["word_original_tables"] = [
                    df.copy(deep=True) for df in tables
                ]

                st.session_state["word_working_tables"] = [
                    df.copy(deep=True) for df in tables
                ]

            elif file_extension == ".json":
                json_text = original_bytes.decode("utf-8-sig")
                json.loads(json_text)

                st.session_state["json_original_text"] = json_text
                st.session_state["json_working_text"] = json_text

            elif file_extension == ".pdf":
                extracted_text, page_count = extract_pdf_text(
                    original_bytes
                )

                st.session_state["pdf_original_text"] = extracted_text
                st.session_state["pdf_working_text"] = extracted_text
                st.session_state["pdf_page_count"] = page_count

            st.session_state["file_editor_signature"] = file_signature

        except Exception as error:
            st.error(f"Could not open this file: {error}")
            return

    # ==================================================
    # FILE INFORMATION
    # ==================================================

    st.markdown("---")
    st.subheader("📁 File Information")

    info_col1, info_col2 = st.columns(2)

    info_col1.write("**File name:**")
    info_col1.write(uploaded_file.name)

    info_col2.write("**File format:**")
    info_col2.write(file_extension.upper())

    # ==================================================
    # PDF EDITOR
    # ==================================================

    if file_extension == ".pdf":

        st.markdown("---")
        st.subheader("📄 PDF Text Editor")

        original_text = st.session_state["pdf_original_text"]
        working_text = st.session_state["pdf_working_text"]
        page_count = st.session_state["pdf_page_count"]

        metric1, metric2 = st.columns(2)

        metric1.metric("PDF Pages", page_count)
        metric2.metric("Extracted Characters", len(original_text))

        if not original_text.strip():
            st.warning(
                "No readable text was extracted from this PDF. "
                "It may be a scanned or image-only PDF."
            )
            st.info(
                "OCR support is needed for this type of document."
            )
            return

        st.markdown("---")
        st.subheader("✏️ Edit PDF Text")

        if st.button(
            "↩️ Reset All Changes",
            use_container_width=True,
            key="pdf_reset_button"
        ):
            st.session_state["pdf_working_text"] = original_text

            st.session_state.pop(
                f"pdf_editor_{file_signature}",
                None
            )

            st.rerun()

        editor_key = f"pdf_editor_{file_signature}"

        edited_text = st.text_area(
            "Extracted PDF Text",
            value=working_text,
            height=450,
            key=editor_key
        )

        st.session_state["pdf_working_text"] = edited_text

        st.markdown("---")
        st.subheader("👀 Corrected Text Preview")

        st.text(edited_text[:10000])

        if len(edited_text) > 10000:
            st.caption(
                "Preview limited to the first 10,000 characters."
            )

        st.markdown("---")
        st.subheader("📊 PDF Information")

        info1, info2 = st.columns(2)

        info1.metric("Original Characters", len(original_text))

        info2.metric(
            "Edited Characters",
            len(edited_text),
            delta=len(edited_text) - len(original_text)
        )

        st.markdown("---")
        st.subheader("⬇️ Download Corrected PDF")

        st.warning(
            "The downloaded PDF is rebuilt from extracted text. "
            "The original layout, images, tables and formatting "
            "will not be preserved."
        )

        try:
            if edited_text.strip():
                download_data = create_pdf_download(edited_text)

                download_name = (
                    Path(uploaded_file.name).stem
                    + "_corrected.pdf"
                )

                st.download_button(
                    label="⬇️ Download Corrected PDF",
                    data=download_data,
                    file_name=download_name,
                    mime="application/pdf",
                    use_container_width=True
                )

                st.success("Your corrected PDF is ready.")

            else:
                st.warning(
                    "Enter some text before downloading the PDF."
                )

        except Exception as error:
            st.error(f"Could not prepare the PDF download: {error}")

        st.success("Original PDF protection is active.")
        return

    # ==================================================
    # JSON EDITOR
    # ==================================================

    if file_extension == ".json":

        st.markdown("---")
        st.subheader("🧩 JSON Editor")

        original_text = st.session_state["json_original_text"]
        working_text = st.session_state["json_working_text"]

        original_json = json.loads(original_text)

        if isinstance(original_json, dict):
            json_type = "JSON Object"
        elif isinstance(original_json, list):
            json_type = "JSON Array"
        else:
            json_type = "JSON Value"

        col1, col2 = st.columns(2)

        col1.metric("JSON Type", json_type)

        col2.metric(
            "File Size",
            f"{len(original_text.encode('utf-8'))} bytes"
        )

        st.markdown("---")
        st.subheader("✏️ Edit JSON Content")

        if st.button(
            "↩️ Reset All Changes",
            use_container_width=True,
            key="json_reset_button"
        ):
            st.session_state["json_working_text"] = original_text

            st.session_state.pop(
                f"json_editor_{file_signature}",
                None
            )

            st.rerun()

        edited_text = st.text_area(
            "JSON Content",
            value=working_text,
            height=400,
            key=f"json_editor_{file_signature}"
        )

        st.session_state["json_working_text"] = edited_text

        st.markdown("---")
        st.subheader("🔍 JSON Validation")

        try:
            parsed_json = json.loads(edited_text)

            st.success(
                "Valid JSON! Your content can be downloaded."
            )

            st.markdown("---")
            st.subheader("👀 JSON Preview")

            formatted_json = json.dumps(
                parsed_json,
                indent=4,
                ensure_ascii=False
            )

            st.code(formatted_json, language="json")

            st.markdown("---")
            st.subheader("📊 JSON Information")

            st.metric(
                "Top-Level Items",
                len(parsed_json)
                if isinstance(parsed_json, (dict, list))
                else 1
            )

            st.markdown("---")
            st.subheader("⬇️ Download Corrected JSON")

            download_data = json.dumps(
                parsed_json,
                indent=4,
                ensure_ascii=False
            ).encode("utf-8")

            download_name = (
                Path(uploaded_file.name).stem
                + "_corrected.json"
            )

            st.download_button(
                label="⬇️ Download Corrected JSON",
                data=download_data,
                file_name=download_name,
                mime="application/json",
                use_container_width=True
            )

        except json.JSONDecodeError as error:
            st.error(f"Invalid JSON: {error.msg}")

            st.warning(
                f"Check line {error.lineno}, column {error.colno}."
            )

            st.info(
                "Correct the errors before downloading."
            )

        st.markdown("---")
        st.success("Original JSON protection is active.")

        # Converter uses the edited JSON text
        try:
            if json.loads(edited_text) is not None:
                render_file_converter(
                    file_extension,
                    json_text=edited_text
                )
        except json.JSONDecodeError:
            st.info(
                "Fix JSON validation errors to enable conversion."
            )

        return

    # ==================================================
    # WORD EDITOR
    # ==================================================

    if file_extension == ".docx":

        st.markdown("---")
        st.subheader("📄 Word Document Editor")

        original_paragraphs = st.session_state[
            "word_original_paragraphs"
        ]

        working_paragraphs = st.session_state[
            "word_working_paragraphs"
        ]

        original_tables = st.session_state[
            "word_original_tables"
        ]

        working_tables = st.session_state[
            "word_working_tables"
        ]

        metric1, metric2, metric3 = st.columns(3)

        metric1.metric("Paragraphs", len(working_paragraphs))
        metric2.metric("Tables", len(working_tables))

        metric3.metric(
            "Table Rows",
            sum(len(table) for table in working_tables)
        )

        st.markdown("---")
        st.subheader("✏️ Edit Word Content")

        if st.button(
            "↩️ Reset All Changes",
            use_container_width=True,
            key="word_reset_button"
        ):
            st.session_state["word_working_paragraphs"] = (
                original_paragraphs.copy(deep=True)
            )

            st.session_state["word_working_tables"] = [
                df.copy(deep=True)
                for df in original_tables
            ]

            st.session_state.pop(
                f"word_paragraph_editor_{file_signature}",
                None
            )

            for index in range(len(original_tables)):
                st.session_state.pop(
                    f"word_table_editor_{file_signature}_{index}",
                    None
                )

            st.rerun()

        st.markdown("### 1. Edit Paragraphs")

        edited_paragraphs = st.data_editor(
            working_paragraphs,
            use_container_width=True,
            hide_index=True,
            disabled=["Paragraph"],
            num_rows="fixed",
            key=f"word_paragraph_editor_{file_signature}"
        )

        st.session_state["word_working_paragraphs"] = (
            edited_paragraphs.copy(deep=True)
        )

        st.markdown("---")
        st.markdown("### 2. Edit Word Tables")

        edited_tables = []

        if not working_tables:
            st.info(
                "This Word document does not contain any tables."
            )

        for index, dataframe in enumerate(working_tables):
            st.markdown(f"**Table {index + 1}**")

            edited_table = st.data_editor(
                dataframe,
                use_container_width=True,
                hide_index=True,
                num_rows="fixed",
                key=f"word_table_editor_{file_signature}_{index}"
            )

            edited_tables.append(
                edited_table.copy(deep=True)
            )

        st.session_state["word_working_tables"] = edited_tables

        st.markdown("---")
        st.subheader("👀 Preview Edited Word Content")

        for _, row in edited_paragraphs.iterrows():
            text = row["Text"]

            if pd.isna(text):
                text = ""

            if str(text).strip():
                st.write(str(text))

        for index, dataframe in enumerate(edited_tables):
            st.caption(f"Table {index + 1}")

            st.dataframe(
                dataframe,
                use_container_width=True
            )

        st.markdown("---")
        st.subheader("⬇️ Download Corrected Word File")

        try:
            download_data = create_word_download(
                original_bytes,
                edited_paragraphs,
                edited_tables
            )

            download_name = (
                Path(uploaded_file.name).stem
                + "_corrected.docx"
            )

            st.download_button(
                label="⬇️ Download Corrected Word",
                data=download_data,
                file_name=download_name,
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "wordprocessingml.document"
                ),
                use_container_width=True
            )

        except Exception as error:
            st.error(f"Could not prepare Word download: {error}")

        st.success("Original Word document protection is active.")
        return

    # ==================================================
    # CSV AND EXCEL EDITOR
    # ==================================================

    original_sheets = st.session_state[
        "file_editor_original_sheets"
    ]

    working_sheets = st.session_state[
        "file_editor_working_sheets"
    ]

    if file_extension in [".xlsx", ".xls"]:

        sheet_names = list(original_sheets.keys())

        st.markdown("---")
        st.subheader("📑 Select Worksheet")

        selected_sheet = st.selectbox(
            "Choose the worksheet you want to edit",
            sheet_names,
            key=f"sheet_selector_{file_signature}"
        )

    else:
        selected_sheet = "CSV Data"

    working_df = working_sheets[selected_sheet].copy(deep=True)

    st.markdown("---")
    st.subheader("📊 Worksheet Overview")

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric("Rows", len(working_df))
    metric2.metric("Columns", len(working_df.columns))

    metric3.metric(
        "Total Cells",
        len(working_df) * len(working_df.columns)
    )

    st.markdown("---")
    st.subheader("✏️ Edit Your Data")

    if st.button(
        "↩️ Reset All Changes",
        use_container_width=True,
        key=f"data_reset_{file_signature}"
    ):
        st.session_state["file_editor_working_sheets"] = {
            name: df.copy(deep=True)
            for name, df in original_sheets.items()
        }

        for sheet_name in original_sheets:
            st.session_state.pop(
                f"csv_editor_{file_signature}_{sheet_name}",
                None
            )

        st.rerun()

    editor_key = (
        f"csv_editor_{file_signature}_{selected_sheet}"
    )

    edited_df = st.data_editor(
        working_df,
        num_rows="dynamic",
        use_container_width=True,
        key=editor_key
    )

    st.session_state["file_editor_working_sheets"][
        selected_sheet
    ] = edited_df.copy(deep=True)

    working_sheets = st.session_state[
        "file_editor_working_sheets"
    ]

    st.markdown("---")
    st.subheader("👀 Preview Edited Data")

    st.dataframe(
        edited_df,
        use_container_width=True
    )

    st.markdown("---")
    st.subheader("📋 Change Summary")

    original_df = original_sheets[selected_sheet]

    summary1, summary2, summary3 = st.columns(3)

    summary1.metric("Original Rows", len(original_df))

    summary2.metric(
        "Edited Rows",
        len(edited_df),
        delta=len(edited_df) - len(original_df)
    )

    summary3.metric(
        "Edited Columns",
        len(edited_df.columns),
        delta=len(edited_df.columns) - len(original_df.columns)
    )

    st.markdown("---")
    st.subheader("⬇️ Download Corrected File")

    try:
        if file_extension == ".csv":
            download_data = create_csv_download(edited_df)

            download_name = (
                Path(uploaded_file.name).stem
                + "_corrected.csv"
            )

            download_mime = "text/csv"

        else:
            download_data = create_excel_download(
                original_bytes,
                working_sheets,
                selected_sheet,
                file_extension
            )

            download_name = (
                Path(uploaded_file.name).stem
                + "_corrected.xlsx"
            )

            download_mime = (
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )

        st.download_button(
            label="⬇️ Download Corrected File",
            data=download_data,
            file_name=download_name,
            mime=download_mime,
            use_container_width=True
        )

    except Exception as error:
        st.error(f"Could not prepare the download: {error}")

    st.markdown("---")
    st.success(
        "Original file protection is active. "
        "Your uploaded file is not modified."
    )

    # ==================================================
    # FILE FORMAT CONVERTER
    # ==================================================

    render_file_converter(
        file_extension=file_extension,
        working_sheets=working_sheets
    )
