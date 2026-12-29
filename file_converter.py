
import streamlit as st
import pandas as pd
import json
from io import BytesIO


def json_to_dataframe(json_text):
    """Convert supported JSON structures into a DataFrame."""
    data = json.loads(json_text)

    if isinstance(data, list):
        if all(isinstance(item, dict) for item in data):
            return pd.json_normalize(data)
        return pd.DataFrame({"Value": data})

    if isinstance(data, dict):
        if data and all(isinstance(v, list) for v in data.values()):
            return pd.DataFrame(data)

        if data and all(isinstance(v, dict) for v in data.values()):
            return pd.json_normalize(data, sep="_").T.reset_index()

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


def dataframe_to_csv(dataframe):
    return dataframe.to_csv(
        index=False
    ).encode("utf-8-sig")


def render_file_converter(
    file_extension,
    working_sheets=None,
    json_text=None
):
    st.markdown("---")
    st.subheader("🔄 File Format Converter")

    st.write(
        "Convert your uploaded CSV, Excel or JSON file "
        "into another supported format."
    )

    if file_extension not in [".csv", ".xlsx", ".xls", ".json"]:
        st.info(
            "Conversion is currently available for CSV, Excel and JSON files."
        )
        return

    if file_extension == ".csv":
        source_name = "CSV"
        targets = ["Excel (.xlsx)", "JSON (.json)"]

    elif file_extension in [".xlsx", ".xls"]:
        source_name = "Excel"
        targets = ["CSV (.csv)", "JSON (.json)"]

    else:
        source_name = "JSON"
        targets = ["CSV (.csv)", "Excel (.xlsx)"]

    st.caption(f"Current file format: {source_name}")

    target = st.selectbox(
        "Choose the format you want",
        targets,
        key="file_converter_target"
    )

    dataframe = None

    # Get the current working data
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
                key="converter_sheet_selector"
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
        f"Rows: {len(dataframe)} | Columns: {len(dataframe.columns)}"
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
            output_data = dataframe_to_csv(dataframe)
            output_name = "converted_file.csv"
            mime = "text/csv"

        else:
            output_data = dataframe_to_json(dataframe)
            output_name = "converted_file.json"
            mime = "application/json"

        st.download_button(
            "⬇️ Download Converted File",
            data=output_data,
            file_name=output_name,
            mime=mime,
            use_container_width=True,
            key="download_converted_file"
        )

        st.success("Your converted file is ready!")

    except Exception as error:
        st.error(f"Conversion failed: {error}")
