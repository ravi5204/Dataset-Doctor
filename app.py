
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import re
import hashlib
import json
import html
from io import BytesIO
from spellchecker import SpellChecker
from streamlit_mic_recorder import speech_to_text
import streamlit.components.v1 as components

# File Editor
from file_editor import render_file_editor


# ==================================================
# PAGE SETTINGS
# ==================================================

st.set_page_config(
    page_title="Dataset Doctor",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "data": None,
    "filename": None,
    "file_signature": None,
    "spelling_results": pd.DataFrame(),
    "spelling_column": None,
    "assistant_messages": [],
    "last_voice_question": None,
    "app_theme": "Dark"
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# THEME SETTINGS
# ==================================================

theme_choice = st.session_state["app_theme"]

if theme_choice == "Dark":
    bg_color = "#101827"
    sidebar_color = "#172235"
    card_color = "#1D2B40"
    border_color = "#30415A"
    text_color = "#F1F5F9"
    muted_color = "#AAB8CA"
    input_color = "#1D2B40"
    chart_template = "plotly_dark"
    hover_color = "#263952"
else:
    bg_color = "#F4F7FB"
    sidebar_color = "#FFFFFF"
    card_color = "#FFFFFF"
    border_color = "#DCE3ED"
    text_color = "#172033"
    muted_color = "#64748B"
    input_color = "#FFFFFF"
    chart_template = "plotly_white"
    hover_color = "#EDF3FA"


# ==================================================
# PROFESSIONAL DESIGN + ANIMATED SIDEBAR
# ==================================================

st.markdown(f"""
<style>

/* Main application */

.stApp {{
    background-color: {bg_color};
    color: {text_color};
}}

[data-testid="stAppViewContainer"] {{
    background-color: {bg_color};
}}

[data-testid="stMainBlockContainer"] {{
    max-width: 1500px;
    padding-top: 1.2rem;
    padding-bottom: 1.5rem;
    padding-left: 2rem;
    padding-right: 2rem;
}}

/* Reduce unnecessary vertical gaps */

[data-testid="stVerticalBlock"] {{
    gap: 0.65rem;
}}

[data-testid="stHorizontalBlock"] {{
    gap: 0.8rem;
}}

div[data-testid="stElementContainer"] {{
    margin-bottom: 0.05rem;
}}

hr {{
    margin-top: 0.65rem !important;
    margin-bottom: 0.65rem !important;
    border-color: {border_color} !important;
}}

/* Headings */

h1 {{
    color: {text_color} !important;
    font-size: 2rem !important;
    font-weight: 750 !important;
    letter-spacing: -0.6px;
    margin-bottom: 0.35rem !important;
}}

h2 {{
    color: {text_color} !important;
    font-size: 1.45rem !important;
    font-weight: 700 !important;
    margin-top: 0.45rem !important;
    margin-bottom: 0.35rem !important;
}}

h3 {{
    color: {text_color} !important;
    font-size: 1.12rem !important;
    font-weight: 650 !important;
    margin-top: 0.3rem !important;
    margin-bottom: 0.25rem !important;
}}

p, label, span {{
    color: {text_color};
}}

[data-testid="stCaptionContainer"] p {{
    color: {muted_color} !important;
    font-size: 0.85rem;
}}

/* Sidebar */

[data-testid="stSidebar"] {{
    background-color: {sidebar_color};
    border-right: 1px solid {border_color};
}}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
    gap: 0.65rem;
}}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {{
    color: {text_color} !important;
}}

/* Animated sidebar navigation */

[data-testid="stSidebar"] div[role="radiogroup"] {{
    gap: 7px;
}}

[data-testid="stSidebar"] div[role="radiogroup"] label {{
    position: relative;
    display: flex;
    align-items: center;
    min-height: 43px;
    padding: 8px 12px;
    border-radius: 10px;
    border: 1px solid transparent;
    background: transparent;
    cursor: pointer;
    overflow: hidden;
    transition:
        background-color 0.25s ease,
        border-color 0.25s ease,
        transform 0.25s ease,
        box-shadow 0.25s ease;
}}

[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{
    background-color: {hover_color};
    border-color: {border_color};
    transform: translateX(5px);
    box-shadow: 0 3px 10px rgba(0,0,0,0.10);
}}

[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {{
    background: linear-gradient(
        100deg,
        rgba(37,99,235,0.24),
        rgba(59,130,246,0.08)
    );
    border-color: #3B82F6;
    box-shadow: 0 3px 12px rgba(37,99,235,0.12);
    transform: translateX(3px);
}}

[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked)::before {{
    content: "";
    position: absolute;
    left: 0;
    top: 7px;
    bottom: 7px;
    width: 4px;
    border-radius: 10px;
    background: #3B82F6;
    animation: sidebarAccent 0.25s ease-out;
}}

[data-testid="stSidebar"] div[role="radiogroup"] label p {{
    font-weight: 550;
    font-size: 0.91rem;
    transition: color 0.2s ease;
}}

[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {{
    color: #60A5FA !important;
    font-weight: 750;
}}

[data-testid="stSidebar"] div[role="radiogroup"] label input {{
    accent-color: #3B82F6;
}}

@keyframes sidebarAccent {{
    from {{
        opacity: 0;
        transform: scaleY(0.2);
    }}
    to {{
        opacity: 1;
        transform: scaleY(1);
    }}
}}

/* Metric cards */

div[data-testid="stMetric"] {{
    background-color: {card_color};
    padding: 13px 15px;
    border-radius: 12px;
    border: 1px solid {border_color};
    min-height: 105px;
    box-shadow: 0 2px 7px rgba(0,0,0,0.04);
    transition: border-color 0.2s ease, transform 0.2s ease;
}}

div[data-testid="stMetric"]:hover {{
    border-color: #3B82F6;
    transform: translateY(-2px);
}}

div[data-testid="stMetricLabel"] {{
    color: {muted_color} !important;
    font-size: 0.82rem !important;
}}

div[data-testid="stMetricValue"] {{
    color: {text_color} !important;
    font-size: 1.65rem !important;
    font-weight: 750 !important;
}}

div[data-testid="stMetricDelta"] {{
    font-size: 0.75rem;
}}

/* Buttons */

.stButton button {{
    background-color: #2563EB;
    color: #FFFFFF !important;
    border: 1px solid #2563EB;
    border-radius: 9px;
    min-height: 38px;
    font-weight: 600;
    transition: all 0.2s ease;
}}

.stButton button:hover {{
    background-color: #1D4ED8;
    border-color: #1D4ED8;
    color: #FFFFFF !important;
    transform: translateY(-1px);
}}

/* Inputs */

div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input,
div[data-testid="stSelectbox"] div[data-baseweb="select"] {{
    background-color: {input_color};
    color: {text_color};
    border-radius: 9px;
    border-color: {border_color};
}}

div[data-testid="stTextInput"] input {{
    min-height: 42px;
}}

/* Data tables */

div[data-testid="stDataFrame"],
div[data-testid="stTable"] {{
    border: 1px solid {border_color};
    border-radius: 10px;
    overflow: hidden;
}}

/* Containers and expanders */

div[data-testid="stVerticalBlockBorderWrapper"] {{
    border-color: {border_color};
    border-radius: 12px;
}}

[data-testid="stExpander"] {{
    border: 1px solid {border_color};
    border-radius: 10px;
    background-color: {card_color};
}}

[data-testid="stExpander"] summary {{
    font-weight: 600;
}}

/* Chat */

div[data-testid="stChatMessage"] {{
    border: 1px solid {border_color};
    border-radius: 13px;
    padding: 12px 15px;
    margin-bottom: 5px;
}}

/* Progress bar */

div[data-testid="stProgressBar"] > div {{
    border-radius: 20px;
}}

/* File uploader */

[data-testid="stFileUploader"] {{
    background-color: {card_color};
    border: 1px dashed {border_color};
    border-radius: 10px;
    padding: 8px;
}}

/* Alerts */

div[data-testid="stAlert"] {{
    border-radius: 10px;
}}

/* Plotly charts */

div[data-testid="stPlotlyChart"] {{
    background-color: {card_color};
    border: 1px solid {border_color};
    border-radius: 12px;
    padding: 5px;
}}

/* Smaller screens */

@media (max-width: 768px) {{
    [data-testid="stMainBlockContainer"] {{
        padding-left: 0.8rem;
        padding-right: 0.8rem;
        padding-top: 0.8rem;
    }}

    h1 {{
        font-size: 1.55rem !important;
    }}

    h2 {{
        font-size: 1.2rem !important;
    }}

    div[data-testid="stMetric"] {{
        padding: 10px;
        min-height: 90px;
    }}

    div[data-testid="stMetricValue"] {{
        font-size: 1.3rem !important;
    }}
}}

</style>
""", unsafe_allow_html=True)


# ==================================================
# LOAD DATASET
# ==================================================

def load_dataset(uploaded_file):

    file_bytes = uploaded_file.getvalue()

    if uploaded_file.name.lower().endswith(".csv"):

        try:
            df = pd.read_csv(
                BytesIO(file_bytes),
                encoding="utf-8",
                keep_default_na=True
            )

        except UnicodeDecodeError:

            df = pd.read_csv(
                BytesIO(file_bytes),
                encoding="latin1",
                keep_default_na=True
            )

    else:

        df = pd.read_excel(
            BytesIO(file_bytes),
            keep_default_na=True
        )

    return df


# ==================================================
# DATA QUALITY ANALYSIS
# ==================================================

def analyse_dataset(df):

    missing_counts = df.isna().sum()

    blank_counts = {}

    for column in df.columns:

        blank_counts[column] = int(
            df[column].map(
                lambda value: (
                    isinstance(value, str)
                    and value.strip() == ""
                )
            ).sum()
        )

    blank_counts = pd.Series(blank_counts)

    total_missing = int(missing_counts.sum())
    total_blank = int(blank_counts.sum())
    duplicate_rows = int(df.duplicated().sum())

    total_rows = len(df)
    total_columns = len(df.columns)
    total_cells = total_rows * total_columns

    numeric_columns = df.select_dtypes(
        include=np.number
    ).columns

    suspicious_counts = {}

    for column in numeric_columns:

        suspicious_counts[column] = int(
            (df[column] < 0).sum()
        )

    total_suspicious = sum(suspicious_counts.values())

    if total_cells > 0 and total_rows > 0:

        cell_problem_rate = (
            total_missing + total_blank
        ) / total_cells

        duplicate_rate = duplicate_rows / total_rows

        score = max(
            0,
            round(
                100 * (
                    1
                    - 0.7 * cell_problem_rate
                    - 0.3 * duplicate_rate
                )
            )
        )

    else:
        score = 0

    return {
        "missing_counts": missing_counts,
        "blank_counts": blank_counts,
        "total_missing": total_missing,
        "total_blank": total_blank,
        "duplicate_rows": duplicate_rows,
        "total_rows": total_rows,
        "total_columns": total_columns,
        "total_cells": total_cells,
        "suspicious_counts": suspicious_counts,
        "total_suspicious": total_suspicious,
        "score": score
    }


# ==================================================
# DUPLICATE ROW HELPER
# ==================================================

def get_duplicate_rows(df):

    duplicate_mask = df.duplicated(keep=False)

    duplicate_data = df.loc[duplicate_mask].copy()

    if duplicate_data.empty:
        return duplicate_data.reset_index(drop=True)

    duplicate_data.insert(
        0,
        "Row",
        duplicate_data.index.to_numpy() + 1
    )

    return duplicate_data.reset_index(drop=True)


# ==================================================
# SPELLING DETECTION
# ==================================================

DEFAULT_WORDS = [
    "bengaluru", "bangalore", "mysuru", "mysore",
    "mangalore", "mangaluru", "chennai", "hyderabad",
    "delhi", "mumbai", "karnataka", "india",
    "kiran", "ravi", "anil", "priya", "arun",
    "python", "streamlit", "dataset", "doctor",
    "excel", "pandas", "numpy", "catia",
    "mechatronics", "engineering", "marketing",
    "department", "salary", "description"
]


def check_spelling(df, selected_columns, ignored_words=""):

    spell = SpellChecker()

    custom_words = [
        word.strip().lower()
        for word in ignored_words.split(",")
        if word.strip()
    ]

    allowed_words = DEFAULT_WORDS + custom_words

    spell.word_frequency.load_words(allowed_words)

    spelling_errors = []

    for column in selected_columns:

        for row_position, value in enumerate(
            df[column].tolist(),
            start=1
        ):

            if pd.isna(value):
                continue

            text_value = str(value)

            words = re.findall(
                r"[A-Za-z]+(?:'[A-Za-z]+)?",
                text_value
            )

            for word in words:

                if len(word) < 3 or word.isupper():
                    continue

                lower_word = word.lower()

                if lower_word in allowed_words:
                    continue

                if lower_word not in spell:

                    suggestion = spell.correction(lower_word)

                    if suggestion is None:
                        suggestion = "No suggestion"

                    spelling_errors.append({
                        "Row": row_position,
                        "Column": column,
                        "Incorrect Word": word,
                        "Suggested Word": suggestion,
                        "Original Text": text_value
                    })

    return pd.DataFrame(spelling_errors)


def get_automatic_spelling_results(df):

    text_columns = df.select_dtypes(
        include=["object", "string"]
    ).columns.tolist()

    if not text_columns:
        return pd.DataFrame()

    return check_spelling(df, text_columns)


# ==================================================
# ANOMALY DETECTION
# ==================================================

def detect_anomalies(df, method="IQR"):

    numeric_columns = df.select_dtypes(
        include=np.number
    ).columns.tolist()

    all_anomalies = []

    for column in numeric_columns:

        values = pd.to_numeric(
            df[column],
            errors="coerce"
        )

        valid_values = values.dropna()

        if len(valid_values) < 5:
            continue

        if method == "IQR":

            q1 = valid_values.quantile(0.25)
            q3 = valid_values.quantile(0.75)
            iqr = q3 - q1

            lower_limit = q1 - 1.5 * iqr
            upper_limit = q3 + 1.5 * iqr

            mask = (
                (values < lower_limit)
                | (values > upper_limit)
            )

        else:

            mean = valid_values.mean()
            std = valid_values.std()

            if pd.isna(std) or std == 0:
                continue

            z_scores = (values - mean) / std

            mask = z_scores.abs() > 3

            lower_limit = mean - 3 * std
            upper_limit = mean + 3 * std

        anomaly_positions = np.where(
            mask.fillna(False).to_numpy()
        )[0]

        for position in anomaly_positions:

            all_anomalies.append({
                "Row": int(position + 1),
                "Column": column,
                "Value": values.iloc[position],
                "Method": method,
                "Lower Limit": round(float(lower_limit), 2),
                "Upper Limit": round(float(upper_limit), 2)
            })

    return pd.DataFrame(all_anomalies)


# ==================================================
# PROBLEMATIC ROW FINDER
# ==================================================

def get_problem_rows(
    df,
    results,
    spelling_results,
    anomaly_results
):

    row_issues = {}

    def add_issue(row_number, issue, detail):

        if row_number not in row_issues:

            row_issues[row_number] = {
                "Row": row_number,
                "Issues": [],
                "Details": []
            }

        if issue not in row_issues[row_number]["Issues"]:
            row_issues[row_number]["Issues"].append(issue)

        row_issues[row_number]["Details"].append(detail)

    for position in range(len(df)):

        row = df.iloc[position]
        missing_columns = row[row.isna()].index.tolist()

        if missing_columns:

            add_issue(
                position + 1,
                "Missing Values",
                "Missing: " + ", ".join(map(str, missing_columns))
            )

    for column in df.columns:

        for position, value in enumerate(df[column].tolist()):

            if isinstance(value, str) and value.strip() == "":

                add_issue(
                    position + 1,
                    "Blank Cells",
                    f"Blank cell in column '{column}'"
                )

    duplicate_mask = df.duplicated(keep=False)

    for position in np.where(duplicate_mask.to_numpy())[0]:

        add_issue(
            position + 1,
            "Duplicate Rows",
            "This row belongs to a group of repeated rows."
        )

    numeric_columns = df.select_dtypes(
        include=np.number
    ).columns.tolist()

    for column in numeric_columns:

        negative_positions = np.where(
            (df[column] < 0).fillna(False).to_numpy()
        )[0]

        for position in negative_positions:

            value = df.iloc[position][column]

            add_issue(
                position + 1,
                "Suspicious Negative Value",
                f"{column} contains {value}"
            )

    if not spelling_results.empty:

        for _, item in spelling_results.iterrows():

            add_issue(
                int(item["Row"]),
                "Possible Spelling Mistake",
                (
                    f"'{item['Incorrect Word']}' in "
                    f"{item['Column']} "
                    f"(suggestion: {item['Suggested Word']})"
                )
            )

    if not anomaly_results.empty:

        for _, item in anomaly_results.iterrows():

            add_issue(
                int(item["Row"]),
                "Numeric Anomaly",
                (
                    f"{item['Column']} contains unusual value "
                    f"{item['Value']}"
                )
            )

    output = []

    for row_number in sorted(row_issues.keys()):

        item = row_issues[row_number]

        output.append({
            "Row": item["Row"],
            "Issues": ", ".join(item["Issues"]),
            "Details": " | ".join(item["Details"])
        })

    return pd.DataFrame(
        output,
        columns=["Row", "Issues", "Details"]
    )


# ==================================================
# DATASET RECOMMENDATIONS
# ==================================================

def get_recommendations(
    df,
    results,
    spelling_results,
    anomaly_results,
    problem_rows
):

    recommendations = []

    if results["total_missing"] > 0:

        recommendations.append(
            f"1. Fix {results['total_missing']} missing values. "
            "Check whether each value should be filled, marked as unknown, "
            "or left empty."
        )

    if results["total_blank"] > 0:

        recommendations.append(
            f"2. Clean {results['total_blank']} whitespace-only blank cells. "
            "Decide whether they should be treated as missing values."
        )

    if results["duplicate_rows"] > 0:

        recommendations.append(
            f"3. Review {results['duplicate_rows']} duplicate row(s). "
            "Confirm whether they are accidental repeats before removing them."
        )

    if results["total_suspicious"] > 0:

        recommendations.append(
            f"4. Review {results['total_suspicious']} negative numeric values. "
            "Negative values may be valid in some datasets."
        )

    if not anomaly_results.empty:

        recommendations.append(
            f"5. Investigate {len(anomaly_results)} numeric anomalies. "
            "Verify them against the original records and business rules."
        )

    if not spelling_results.empty:

        recommendations.append(
            f"6. Review {len(spelling_results)} possible spelling mistakes. "
            "Check the original text before accepting any suggested correction."
        )

    if not recommendations:

        recommendations.append(
            "No problems were detected by the current checks. "
            "You should still verify that the dataset follows your "
            "actual business rules."
        )

    return recommendations


# ==================================================
# CORRECTION GUIDANCE
# ==================================================

def get_missing_value_guidance(df, results):

    guidance = []

    for column in df.columns:

        missing_count = int(df[column].isna().sum())

        if missing_count == 0:
            continue

        if pd.api.types.is_numeric_dtype(df[column]):

            median_value = df[column].median()

            guidance.append(
                f"- {column}: {missing_count} missing value(s). "
                f"The median is {median_value}. Consider using it "
                "only if median imputation makes sense."
            )

        else:

            mode_values = df[column].mode(dropna=True)

            if not mode_values.empty:

                common_value = mode_values.iloc[0]

                guidance.append(
                    f"- {column}: {missing_count} missing value(s). "
                    f"The most common value is '{common_value}'. "
                    "Consider using it only if appropriate."
                )

            else:

                guidance.append(
                    f"- {column}: {missing_count} missing value(s). "
                    "There are no available values to suggest a replacement."
                )

    if not guidance:
        return "No missing values were detected."

    return "\n".join(guidance)


# ==================================================
# BIGGEST PROBLEMS ANALYSIS
# ==================================================

def get_biggest_problems_answer(
    results,
    spelling_results,
    anomaly_results
):

    issues = [
        ("Missing values", results["total_missing"],
         "Investigate missing information and decide how to handle it."),
        ("Blank cells", results["total_blank"],
         "Check empty text cells and decide whether they should be missing values."),
        ("Duplicate rows", results["duplicate_rows"],
         "Review repeated records before removing accidental duplicates."),
        ("Negative numeric values", results["total_suspicious"],
         "Check whether negative numbers are valid for their columns."),
        ("Numeric anomalies", len(anomaly_results),
         "Verify unusual numbers against the original records."),
        ("Possible spelling mistakes", len(spelling_results),
         "Review suggested corrections; names and technical terms may be valid.")
    ]

    found_issues = [
        item for item in issues if item[1] > 0
    ]

    if not found_issues:

        return (
            "Good news! The current checks did not detect any of the "
            "listed problems in your dataset.\n\n"
            "This does not guarantee that every value is correct. "
            "You should still check your business rules and data meanings."
        )

    ranked_issues = sorted(
        found_issues,
        key=lambda item: item[1],
        reverse=True
    )

    lines = [
        "## Biggest Problems in Your Dataset",
        "",
        f"I found {len(found_issues)} categories with detected issues.",
        "",
        "### Detected problems"
    ]

    for name, count, explanation in ranked_issues:

        lines.append(f"- **{name}: {count}**")
        lines.append(f"  {explanation}")

    lines.extend([
        "",
        "### Recommended fixing order",
        "",
        "1. Investigate missing values and blank cells.",
        "2. Review duplicate records.",
        "3. Verify negative values and numerical anomalies.",
        "4. Review possible spelling mistakes.",
        "",
        "### Important",
        "",
        "These issue categories can overlap. For example, one row may "
        "contain a missing value and a spelling mistake. The counts "
        "should not be added together as a count of unique errors.",
        "",
        "Do not automatically delete or replace values. Verify them "
        "against the original data first."
    ])

    return "\n".join(lines)


# ==================================================
# DATASET ASSISTANT
# ==================================================

def get_assistant_answer(
    question,
    df,
    results,
    spelling_results,
    anomaly_results
):

    q = question.lower().strip()

    if not q:
        return "Please ask a question about your dataset."

    total_spelling = len(spelling_results)

    if spelling_results.empty:
        unique_words = 0
    else:
        unique_words = spelling_results[
            "Incorrect Word"
        ].str.lower().nunique()

    problem_rows = get_problem_rows(
        df,
        results,
        spelling_results,
        anomaly_results
    )

    recommendations = get_recommendations(
        df,
        results,
        spelling_results,
        anomaly_results,
        problem_rows
    )

    # HELP

    if any(word in q for word in [
        "help", "what can you do", "commands", "examples"
    ]):

        return """
## I am your Dataset Doctor Assistant!

You can ask me:

**Dataset information**
- Give me a dataset summary.
- How many records are there?
- What are my column names?

**Find problems**
- Which rows have errors?
- Which rows have missing values?
- Show duplicate rows.
- Which rows have spelling mistakes?
- Show numeric anomalies.

**Understand problems**
- Why are missing values a problem?
- How can I fix missing values?
- Suggest spelling corrections.
- Why are negative values suspicious?

**Recommendations**
- What should I fix first?
- What are the biggest problems in my dataset?
- Is my dataset ready for machine learning?
- Give me recommendations.

I analyse the uploaded dataset using Python-based rules.
"""

    # BIGGEST PROBLEMS

    biggest_problem_phrases = [
        "biggest problem", "biggest problems",
        "main problem", "main problems",
        "major problem", "major problems",
        "most serious problem", "most serious problems",
        "overall problem", "overall problems",
        "problems in my dataset", "problems in the dataset",
        "issues in my dataset", "issues in the dataset",
        "what is wrong with my dataset",
        "what's wrong with my dataset",
        "what is wrong in my dataset",
        "what is wrong with the dataset",
        "analyse my dataset", "analyze my dataset",
        "analyse the dataset", "analyze the dataset",
        "check my entire dataset", "check the entire dataset",
        "what is the issue with my dataset",
        "what are the issues"
    ]

    if any(phrase in q for phrase in biggest_problem_phrases):

        return get_biggest_problems_answer(
            results,
            spelling_results,
            anomaly_results
        )

    # DATASET READINESS

    if any(phrase in q for phrase in [
        "ready for machine learning",
        "ready for ml",
        "suitable for machine learning",
        "suitable for ml",
        "use for machine learning",
        "use this dataset for ml"
    ]):

        if (
            results["total_missing"] == 0
            and results["total_blank"] == 0
            and results["duplicate_rows"] == 0
            and results["total_suspicious"] == 0
            and spelling_results.empty
            and anomaly_results.empty
        ):

            return (
                "Your dataset passed the current automated checks. "
                "However, this does not guarantee that it is ready for "
                "machine learning. You should also check labels, data types, "
                "class balance, leakage and whether the features are relevant."
            )

        return (
            "Your dataset needs further review before machine learning.\n\n"
            + get_biggest_problems_answer(
                results,
                spelling_results,
                anomaly_results
            )
            + "\n\nAfter cleaning, check data types, target labels, "
            "class balance and data leakage."
        )

    # SUMMARY

    if any(word in q for word in [
        "summary", "overview", "describe dataset",
        "about dataset", "dataset details"
    ]):

        return (
            "## Dataset Summary\n\n"
            f"Records: {results['total_rows']}\n\n"
            f"Columns: {results['total_columns']}\n\n"
            f"Total cells: {results['total_cells']}\n\n"
            f"Missing values: {results['total_missing']}\n\n"
            f"Blank cells: {results['total_blank']}\n\n"
            f"Duplicate rows: {results['duplicate_rows']}\n\n"
            f"Spelling occurrences: {total_spelling}\n\n"
            f"Unique incorrect words: {unique_words}\n\n"
            f"Numeric anomalies: {len(anomaly_results)}\n\n"
            f"Quality score: {results['score']} out of 100\n\n"
            "Columns:\n"
            + ", ".join(map(str, df.columns))
        )

    # RECOMMENDATIONS

    if any(word in q for word in [
        "recommend", "fix first", "improve dataset",
        "what should i fix", "what to fix",
        "how to improve", "next step",
        "how can i improve", "suggest improvements"
    ]):

        return (
            "## Recommended Actions\n\n"
            + "\n\n".join(recommendations)
            + "\n\nAlways verify the original data before changing or deleting values."
        )

    # PROBLEMATIC ROWS

    if any(word in q for word in [
        "problematic rows", "which rows have errors",
        "rows have errors", "show problem rows",
        "rows with problems", "find errors",
        "show all errors", "which rows are wrong",
        "show rows with issues", "find problematic records"
    ]):

        if problem_rows.empty:
            return "No problems were detected in the rows by the current checks."

        return (
            f"Found {len(problem_rows)} row(s) with one or more detected issues:\n\n"
            + problem_rows.to_string(index=False)
        )

    # SPECIFIC ROW

    row_match = re.search(r"\brow\s*(\d+)\b", q)

    if row_match:

        row_number = int(row_match.group(1))

        if row_number < 1 or row_number > len(df):

            return (
                f"Row {row_number} does not exist. "
                f"Your dataset has {len(df)} rows."
            )

        row_data = df.iloc[row_number - 1]

        row_text = "\n".join(
            f"{column}: {value}"
            for column, value in row_data.items()
        )

        matching_problem = problem_rows[
            problem_rows["Row"] == row_number
        ]

        if matching_problem.empty:
            issue_text = "No problems were detected in this row."
        else:
            issue_text = matching_problem.iloc[0]["Details"]

        return (
            f"## Row {row_number} Details\n\n"
            f"Original values:\n\n{row_text}\n\n"
            f"Detected issues:\n\n{issue_text}"
        )

    # DUPLICATES

    if any(word in q for word in [
        "duplicate", "duplicated", "repeated row",
        "repeated rows", "repeated records",
        "same records", "identical entries",
        "same data twice"
    ]):

        duplicate_count = results["duplicate_rows"]

        if duplicate_count == 0:
            return "No duplicate rows were found in your dataset."

        duplicate_data = get_duplicate_rows(df)

        return (
            f"Your dataset contains {duplicate_count} extra duplicate row(s).\n\n"
            f"Found {len(duplicate_data)} row(s) belonging to duplicate groups:\n\n"
            + duplicate_data.to_string(index=False)
            + "\n\nReview them before deleting anything."
        )

    # MISSING VALUE EXPLANATION

    if "why" in q and any(word in q for word in [
        "missing", "null", "empty"
    ]):

        return (
            "A missing value means that a cell has no stored value.\n\n"
            "Missing values can cause problems such as incorrect "
            "statistical calculations, errors in some machine learning "
            "algorithms, and incomplete reports.\n\n"
            "Investigate why the value is missing before choosing a replacement."
        )

    # FIX MISSING VALUES

    if any(word in q for word in [
        "fix missing", "fill missing", "replace missing",
        "handle missing", "impute", "how to handle null"
    ]):

        return (
            "## Missing Value Suggestions\n\n"
            + get_missing_value_guidance(df, results)
            + "\n\nThese are suggestions, not automatic changes."
        )

    # MISSING VALUES

    if any(word in q for word in [
        "missing", "null", "not filled",
        "empty value", "empty values"
    ]):

        if "row" in q:

            missing_rows = []

            for position in range(len(df)):

                missing_columns = (
                    df.iloc[position][df.iloc[position].isna()]
                    .index.tolist()
                )

                if missing_columns:

                    missing_rows.append(
                        f"Row {position + 1}: "
                        + ", ".join(map(str, missing_columns))
                    )

            if not missing_rows:
                return "No rows with missing values were detected."

            return (
                "## Rows Containing Missing Values\n\n"
                + "\n".join(missing_rows)
            )

        if "column" in q or "which" in q:

            details = results["missing_counts"]
            details = details[details > 0]

            if details.empty:
                return "No missing values were detected in any column."

            return (
                "## Missing Values by Column\n\n"
                + "\n".join(
                    f"{column}: {count}"
                    for column, count in details.items()
                )
            )

        return (
            f"Your dataset has {results['total_missing']} missing values."
        )

    # BLANK CELLS

    if any(word in q for word in [
        "blank", "whitespace", "empty cell", "empty cells"
    ]):

        blank_rows = []

        for position in range(len(df)):

            blank_columns = []

            for column in df.columns:

                value = df.iloc[position][column]

                if isinstance(value, str) and value.strip() == "":
                    blank_columns.append(column)

            if blank_columns:

                blank_rows.append(
                    f"Row {position + 1}: "
                    + ", ".join(blank_columns)
                )

        if not blank_rows:
            return "No whitespace-only blank cells were detected."

        return (
            f"Total blank cells: {results['total_blank']}\n\n"
            "## Rows Containing Blank Cells\n\n"
            + "\n".join(blank_rows)
        )

    # SPELLING CORRECTIONS

    if any(word in q for word in [
        "suggest correction", "spelling suggestion",
        "correct spelling", "spelling correction",
        "suggest spelling", "how to correct spelling",
        "how to fix spelling"
    ]):

        if spelling_results.empty:
            return "No possible spelling mistakes were detected."

        unique_suggestions = (
            spelling_results[
                ["Incorrect Word", "Suggested Word"]
            ]
            .drop_duplicates()
        )

        return (
            "## Possible Spelling Corrections\n\n"
            + unique_suggestions.to_string(index=False)
            + "\n\nVerify each word before changing it."
        )

    # SPELLING MISTAKES

    if any(word in q for word in [
        "spelling", "misspell", "incorrect word",
        "wrong word", "typo", "typing mistake"
    ]):

        if spelling_results.empty:
            return "No possible spelling mistakes were detected."

        if "unique" in q or "different words" in q:

            words = (
                spelling_results["Incorrect Word"]
                .str.lower()
                .drop_duplicates()
                .tolist()
            )

            return (
                f"Unique incorrect words: {unique_words}\n\n"
                + ", ".join(words)
            )

        if "row" in q:

            return (
                "## Rows Containing Possible Spelling Mistakes\n\n"
                + spelling_results[
                    ["Row", "Column", "Incorrect Word", "Suggested Word"]
                ].to_string(index=False)
            )

        return (
            f"I detected {total_spelling} possible spelling mistake "
            f"occurrences across {unique_words} unique incorrect words."
        )

    # ANOMALIES

    if any(word in q for word in [
        "anomaly", "anomalies", "outlier",
        "unusual value", "unusual values",
        "numeric issue", "abnormal value",
        "abnormal values"
    ]):

        if anomaly_results.empty:
            return "No numeric anomalies were detected using the IQR method."

        return (
            f"Detected {len(anomaly_results)} possible numeric anomalies.\n\n"
            + anomaly_results[
                ["Row", "Column", "Value"]
            ].to_string(index=False)
            + "\n\nAnomalies are unusual values, not automatically errors."
        )

    # NEGATIVE VALUES

    if any(word in q for word in [
        "negative", "suspicious value",
        "below zero", "less than zero"
    ]):

        negative_details = []

        for column in results["suspicious_counts"]:

            negative_positions = np.where(
                (df[column] < 0).fillna(False).to_numpy()
            )[0]

            for position in negative_positions:

                negative_details.append(
                    f"Row {position + 1}: "
                    f"{column} = {df.iloc[position][column]}"
                )

        if not negative_details:
            return "No negative numeric values were detected."

        return (
            f"I found {results['total_suspicious']} negative numeric value(s).\n\n"
            + "\n".join(negative_details)
        )

    # RECORDS

    if any(word in q for word in [
        "record", "records", "rows",
        "how many rows", "number of rows"
    ]):

        return (
            f"Your dataset contains {results['total_rows']} records."
        )

    # COLUMNS

    if any(word in q for word in [
        "how many columns", "column count",
        "total columns", "number of columns"
    ]):

        return (
            f"Your dataset contains {results['total_columns']} columns."
        )

    if "column" in q or "fields" in q:

        return (
            "Your dataset columns are:\n\n"
            + ", ".join(map(str, df.columns))
        )

    # QUALITY SCORE

    if any(word in q for word in [
        "quality score", "health score",
        "dataset score", "quality", "healthy"
    ]):

        return (
            f"Your dataset quality score is {results['score']} out of 100.\n\n"
            "This score is based on missing values, blank cells "
            "and duplicate rows."
        )

    # TOTAL PROBLEMS

    if any(word in q for word in [
        "how many problems", "total problems",
        "number of errors", "how many errors",
        "total issues", "how many issues"
    ]):

        return (
            "## Detected Problems\n\n"
            f"Missing values: {results['total_missing']}\n\n"
            f"Blank cells: {results['total_blank']}\n\n"
            f"Duplicate rows: {results['duplicate_rows']}\n\n"
            f"Spelling occurrences: {total_spelling}\n\n"
            f"Numeric anomalies: {len(anomaly_results)}\n\n"
            f"Negative numeric values: {results['total_suspicious']}\n\n"
            "These categories can overlap."
        )

    # FALLBACK

    return (
        "I'm not sure how to answer that question yet.\n\n"
        "Try asking about:\n\n"
        "- Dataset summary\n"
        "- Biggest problems in my dataset\n"
        "- Missing values and blank cells\n"
        "- Duplicate records\n"
        "- Spelling mistakes and corrections\n"
        "- Numeric anomalies and negative values\n"
        "- Problematic rows\n"
        "- Dataset recommendations\n"
        "- Machine learning readiness\n\n"
        "You can also type **help** to see example questions."
    )


# ==================================================
# BROWSER SPEAKER BUTTON
# ==================================================

def show_speaker_button(text, language="en-US", button_id="speaker"):

    safe_text = json.dumps(str(text))
    safe_language = json.dumps(language)
    safe_id = json.dumps(str(button_id))

    speaker_html = f"""
    <div style="display:flex;align-items:center;gap:8px;
                font-family:Arial,sans-serif;margin:2px 0 8px 0;">

        <button id="speak_{html.escape(str(button_id))}"
            style="
                background:transparent;
                color:#A9B9D0;
                border:1px solid #40516A;
                border-radius:20px;
                padding:6px 12px;
                cursor:pointer;
                font-size:13px;
            ">
            🔊 Listen
        </button>

        <span id="status_{html.escape(str(button_id))}"
            style="font-size:12px;color:#94A3B8;">
        </span>

    </div>

    <script>
    const answerText = {safe_text};
    const voiceLanguage = {safe_language};
    const buttonId = {safe_id};

    const speakButton = document.getElementById("speak_" + buttonId);
    const statusText = document.getElementById("status_" + buttonId);

    speakButton.addEventListener("click", function() {{

        if (!("speechSynthesis" in window)) {{
            statusText.textContent = "Speech is not supported by this browser.";
            return;
        }}

        if (window.speechSynthesis.speaking) {{
            window.speechSynthesis.cancel();
            speakButton.innerHTML = "🔊 Listen";
            statusText.textContent = "Stopped";
            return;
        }}

        window.speechSynthesis.cancel();

        const utterance = new SpeechSynthesisUtterance(answerText);

        utterance.lang = voiceLanguage;
        utterance.rate = 1;
        utterance.pitch = 1;

        const voices = window.speechSynthesis.getVoices();

        const matchingVoice = voices.find(
            voice => voice.lang.toLowerCase() === voiceLanguage.toLowerCase()
        );

        if (matchingVoice) {{
            utterance.voice = matchingVoice;
        }}

        utterance.onstart = function() {{
            speakButton.innerHTML = "⏹ Stop";
            statusText.textContent = "Speaking...";
        }};

        utterance.onend = function() {{
            speakButton.innerHTML = "🔊 Listen";
            statusText.textContent = "";
        }};

        utterance.onerror = function() {{
            speakButton.innerHTML = "🔊 Listen";
            statusText.textContent = "Could not play this answer.";
        }};

        window.speechSynthesis.speak(utterance);

    }});
    </script>
    """

    components.html(
        speaker_html,
        height=48,
        scrolling=False
    )


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.title("🩺 Dataset Doctor")
st.sidebar.caption("Your dataset health checker")

st.sidebar.markdown("---")

st.sidebar.subheader("Appearance")

selected_theme = st.sidebar.selectbox(
    "Choose website theme",
    ["Dark", "Light"],
    key="app_theme"
)

uploaded_file = st.sidebar.file_uploader(
    "Upload your dataset",
    type=["csv", "xlsx", "xls"]
)

if uploaded_file is not None:

    file_bytes = uploaded_file.getvalue()

    file_signature = hashlib.sha256(
        file_bytes
    ).hexdigest()

    if file_signature != st.session_state["file_signature"]:

        try:

            df = load_dataset(uploaded_file)

            st.session_state["data"] = df
            st.session_state["filename"] = uploaded_file.name
            st.session_state["file_signature"] = file_signature
            st.session_state["spelling_results"] = pd.DataFrame()
            st.session_state["spelling_column"] = None
            st.session_state["assistant_messages"] = []
            st.session_state["last_voice_question"] = None

            st.sidebar.success(
                "Dataset uploaded successfully!"
            )

        except Exception as error:

            st.sidebar.error(f"Upload error: {error}")


# ==================================================
# NAVIGATION
# ==================================================

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Data Analysis",
        "Data Quality",
        "Spelling Checker",
        "Anomaly Detection",
        "Reports",
        "AI Assistant",
        "File Editor & Correction",
        "File Comparison"
    ],
    label_visibility="visible"
)


# ==================================================
# FILE EDITOR PAGE
# ==================================================

# The editor has its own uploader.
# It works even when no main dataset is uploaded.

if page == "File Editor & Correction":

    render_file_editor()

    st.stop()


# ==================================================
# FILE COMPARISON PAGE
# ==================================================

# The comparison page has its own uploaders.
# It works even when no main dataset is uploaded.

if page == "File Comparison":

    try:
        from file_comparison import render_file_comparison
        render_file_comparison()

    except ImportError:
        st.error(
            "The File Comparison module has not been created yet."
        )
        st.info(
            "Please create file_comparison.py in the same folder "
            "as app.py. I will provide its complete code in the next step."
        )

    st.stop()


# ==================================================
# CHECK DATASET
# ==================================================

df = st.session_state["data"]

if df is None:

    st.title("🩺 Dataset Doctor")
    st.subheader("Welcome to your Dataset Health Checker")

    st.info(
        "Upload a CSV or Excel dataset using the sidebar."
    )

    st.markdown("""
    ### Features

    - Dataset analysis
    - Missing value detection
    - Blank cell detection
    - Duplicate row detection
    - Spelling mistake detection
    - Numeric anomaly detection
    - Data quality dashboard
    - Health reports
    - Dataset Assistant
    - Voice Assistant
    - File Editor & Correction
    - File Comparison
    """)

    st.stop()


# ==================================================
# AUTOMATIC ANALYSIS
# ==================================================

results = analyse_dataset(df)

automatic_spelling_results = get_automatic_spelling_results(df)

total_spelling_occurrences = len(
    automatic_spelling_results
)

if automatic_spelling_results.empty:
    unique_spelling_words = 0
else:
    unique_spelling_words = int(
        automatic_spelling_results[
            "Incorrect Word"
        ].str.lower().nunique()
    )

automatic_anomalies = detect_anomalies(df, "IQR")

total_anomalies = len(automatic_anomalies)

problem_rows = get_problem_rows(
    df,
    results,
    automatic_spelling_results,
    automatic_anomalies
)


# ==================================================
# DASHBOARD
# ==================================================

if page == "Dashboard":

    st.title("📊 Dataset Doctor Dashboard")

    st.caption(
        f"Currently analysing: {st.session_state['filename']}"
    )

    st.markdown("### Dataset Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Records", results["total_rows"])
    col2.metric("Total Columns", results["total_columns"])
    col3.metric("Total Cells", results["total_cells"])

    col4, col5, col6 = st.columns(3)

    col4.metric("Missing Values", results["total_missing"])
    col5.metric("Blank Cells", results["total_blank"])
    col6.metric("Duplicate Rows", results["duplicate_rows"])

    col7, col8, col9, col10 = st.columns(4)

    col7.metric("Total Spelling Mistakes", total_spelling_occurrences)
    col8.metric("Unique Incorrect Words", unique_spelling_words)
    col9.metric("Suspicious Values", results["total_suspicious"])
    col10.metric("Numeric Anomalies", total_anomalies)

    st.markdown("---")

    st.subheader("💚 Data Quality Score")

    st.progress(results["score"] / 100)

    st.metric("Overall Quality", f"{results['score']} / 100")

    st.markdown("---")

    st.subheader("📈 Dataset Issues Overview")

    chart_data = pd.DataFrame({
        "Issue": [
            "Missing Values",
            "Blank Cells",
            "Duplicate Rows",
            "Spelling Mistake Occurrences",
            "Numeric Anomalies"
        ],
        "Count": [
            results["total_missing"],
            results["total_blank"],
            results["duplicate_rows"],
            total_spelling_occurrences,
            total_anomalies
        ]
    })

    fig = px.bar(
        chart_data,
        x="Issue",
        y="Count",
        color="Issue",
        text="Count",
        title="Detected Dataset Issues",
        template=chart_template
    )

    fig.update_traces(textposition="outside")

    fig.update_layout(
        showlegend=False,
        plot_bgcolor=bg_color,
        paper_bgcolor=bg_color,
        font_color=text_color,
        xaxis_title="Issue Category",
        yaxis_title="Number of Issues",
        margin=dict(l=20, r=20, t=55, b=25),
        height=370
    )

    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    st.subheader("🤖 Dataset Insight Summary")

    insight_col1, insight_col2 = st.columns(2)

    with insight_col1:

        st.write(
            f"Found **{results['total_missing']} missing values**, "
            f"**{results['total_blank']} blank cells** and "
            f"**{results['duplicate_rows']} duplicate rows**."
        )

    with insight_col2:

        st.write(
            f"Found **{total_spelling_occurrences} possible spelling "
            f"mistake occurrences** across **{unique_spelling_words} "
            f"unique incorrect words**."
        )

    st.write(
        f"Found **{total_anomalies} possible numeric anomalies** using IQR."
    )

    st.markdown("---")

    st.subheader("✍️ Spelling Detection Preview")

    if automatic_spelling_results.empty:
        st.success("No possible spelling mistakes found.")
    else:
        st.dataframe(
            automatic_spelling_results,
            use_container_width=True
        )

    st.subheader("⚠️ Numeric Anomaly Preview")

    if automatic_anomalies.empty:
        st.success("No numeric anomalies found.")
    else:
        st.dataframe(
            automatic_anomalies,
            use_container_width=True
        )


# ==================================================
# DATA ANALYSIS
# ==================================================

elif page == "Data Analysis":

    st.title("📊 Data Analysis")

    st.subheader("Dataset Preview")

    st.dataframe(df, use_container_width=True)

    st.markdown("---")

    st.subheader("Column Information")

    information = pd.DataFrame({
        "Column Name": df.columns,
        "Data Type": df.dtypes.astype(str).values,
        "Non-Missing Values": df.notna().sum().values,
        "Missing Values": df.isna().sum().values
    })

    st.dataframe(information, use_container_width=True)

    st.markdown("---")

    st.subheader("📈 Statistical Summary")

    st.dataframe(
        df.describe(include="all").transpose(),
        use_container_width=True
    )


# ==================================================
# DATA QUALITY
# ==================================================

elif page == "Data Quality":

    st.title("🔍 Data Quality Checker")

    col1, col2, col3 = st.columns(3)

    col1.metric("Missing Values", results["total_missing"])
    col2.metric("Blank Cells", results["total_blank"])
    col3.metric("Duplicate Rows", results["duplicate_rows"])

    st.markdown("---")

    st.subheader("Missing Values by Column")

    missing_table = pd.DataFrame({
        "Column": results["missing_counts"].index,
        "Missing Values": results["missing_counts"].values
    })

    st.dataframe(missing_table, use_container_width=True)

    st.subheader("Blank Cells by Column")

    blank_table = pd.DataFrame({
        "Column": results["blank_counts"].index,
        "Blank Cells": results["blank_counts"].values
    })

    st.dataframe(blank_table, use_container_width=True)

    st.subheader("Duplicate Rows")

    duplicate_data = get_duplicate_rows(df)

    if duplicate_data.empty:

        st.success("No duplicate rows found.")

    else:

        st.warning(
            f"{results['duplicate_rows']} extra repeated row(s) detected."
        )

        st.caption(
            "The preview shows every row belonging to a duplicate group, "
            "including the original row numbers."
        )

        st.dataframe(
            duplicate_data,
            use_container_width=True
        )

    st.subheader("Suspicious Negative Values")

    if results["suspicious_counts"]:

        suspicious_table = pd.DataFrame({
            "Column": list(results["suspicious_counts"].keys()),
            "Negative Values": list(results["suspicious_counts"].values())
        })

        st.dataframe(suspicious_table, use_container_width=True)

    else:

        st.info("No numeric columns available for this check.")

    st.markdown("---")

    st.subheader("Overall Quality Score")

    st.progress(results["score"] / 100)

    st.metric("Dataset Health", f"{results['score']} / 100")

    st.markdown("---")

    st.subheader("Problematic Rows")

    if problem_rows.empty:

        st.success("No problematic rows detected.")

    else:

        st.write(
            f"{len(problem_rows)} rows contain one or more detected issues."
        )

        st.dataframe(
            problem_rows,
            use_container_width=True
        )


# ==================================================
# SPELLING CHECKER
# ==================================================

elif page == "Spelling Checker":

    st.title("✍️ Spelling & Grammar Checker")

    st.write(
        "Find possible English spelling mistakes in your dataset."
    )

    text_columns = df.select_dtypes(
        include=["object", "string"]
    ).columns.tolist()

    if not text_columns:

        st.warning("No text columns found in this dataset.")

    else:

        selected_column = st.selectbox(
            "Select a text column",
            text_columns
        )

        ignored_words = st.text_input(
            "Words to ignore (separate using commas)",
            placeholder="Example: Bengaluru, CATIA, Ravi"
        )

        st.info(
            "Possible English spelling mistakes will be identified. "
            "You can add names and technical terms to the ignore list."
        )

        if st.button(
            "🔍 Check Spelling",
            use_container_width=True
        ):

            with st.spinner("Checking spelling..."):

                spelling_results = check_spelling(
                    df,
                    [selected_column],
                    ignored_words
                )

            st.session_state["spelling_results"] = spelling_results
            st.session_state["spelling_column"] = selected_column

        if st.session_state["spelling_column"] == selected_column:

            spelling_results = st.session_state["spelling_results"]

            st.markdown("---")

            if spelling_results.empty:

                st.success("No possible spelling mistakes found!")

            else:

                st.warning(
                    f"Found {len(spelling_results)} possible spelling "
                    "mistake occurrences."
                )

                st.subheader("Detected Spelling Mistakes")

                st.dataframe(
                    spelling_results,
                    use_container_width=True
                )

                csv_data = spelling_results.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    "⬇️ Download Spelling Report",
                    data=csv_data,
                    file_name="spelling_report.csv",
                    mime="text/csv"
                )

        else:

            st.info(
                "Select a text column and click Check Spelling."
            )


# ==================================================
# ANOMALY DETECTION
# ==================================================

elif page == "Anomaly Detection":

    st.title("⚠️ Advanced Anomaly Detection")

    st.write(
        "Find unusual numerical values using statistical methods."
    )

    method = st.radio(
        "Select detection method",
        ["IQR", "Z-score"],
        horizontal=True
    )

    st.info(
        "IQR identifies values outside statistical quartile limits. "
        "Z-score identifies values more than 3 standard deviations "
        "from the mean. These are possible anomalies, not guaranteed errors."
    )

    numeric_columns = df.select_dtypes(
        include=np.number
    ).columns.tolist()

    if not numeric_columns:

        st.info("No numeric columns found in this dataset.")

    else:

        selected_column = st.selectbox(
            "Select a numeric column",
            numeric_columns
        )

        values = pd.to_numeric(
            df[selected_column],
            errors="coerce"
        )

        valid_values = values.dropna()

        if len(valid_values) < 5:

            st.warning(
                "At least five numeric values are needed for this check."
            )

        else:

            if method == "IQR":

                q1 = valid_values.quantile(0.25)
                q3 = valid_values.quantile(0.75)
                iqr = q3 - q1

                lower_limit = q1 - 1.5 * iqr
                upper_limit = q3 + 1.5 * iqr

                mask = (
                    (values < lower_limit)
                    | (values > upper_limit)
                )

            else:

                mean = valid_values.mean()
                std = valid_values.std()

                if pd.isna(std) or std == 0:

                    st.info(
                        "All values are identical or have no variation. "
                        "Z-score cannot identify anomalies."
                    )

                    mask = pd.Series(False, index=df.index)

                    lower_limit = mean
                    upper_limit = mean

                else:

                    z_scores = (values - mean) / std

                    mask = z_scores.abs() > 3

                    lower_limit = mean - 3 * std
                    upper_limit = mean + 3 * std

            anomaly_mask = mask.fillna(False)

            anomalies = df.loc[anomaly_mask].copy()

            anomalies.insert(
                0,
                "Row",
                np.flatnonzero(anomaly_mask.to_numpy()) + 1
            )

            col1, col2, col3 = st.columns(3)

            col1.metric("Detected Anomalies", len(anomalies))
            col2.metric("Lower Limit", f"{lower_limit:.2f}")
            col3.metric("Upper Limit", f"{upper_limit:.2f}")

            if anomalies.empty:

                st.success("No anomalies detected.")

            else:

                st.warning("Possible unusual values detected.")

                st.dataframe(
                    anomalies,
                    use_container_width=True
                )

                csv_data = anomalies.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    "⬇️ Download Anomaly Report",
                    data=csv_data,
                    file_name="anomaly_report.csv",
                    mime="text/csv"
                )

    st.markdown("---")

    st.subheader("Automatic Anomaly Analysis Across All Columns")

    if automatic_anomalies.empty:

        st.success("No automatic IQR anomalies detected.")

    else:

        st.metric("Total Automatic Anomalies", total_anomalies)

        st.dataframe(
            automatic_anomalies,
            use_container_width=True
        )

        st.download_button(
            "⬇️ Download All Anomalies",
            data=automatic_anomalies.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="all_anomalies.csv",
            mime="text/csv"
        )

        anomaly_chart = (
            automatic_anomalies.groupby("Column")
            .size()
            .reset_index(name="Anomaly Count")
        )

        fig = px.bar(
            anomaly_chart,
            x="Column",
            y="Anomaly Count",
            color="Column",
            text="Anomaly Count",
            title="Anomalies by Numeric Column",
            template=chart_template
        )

        fig.update_layout(
            plot_bgcolor=bg_color,
            paper_bgcolor=bg_color,
            font_color=text_color,
            showlegend=False,
            margin=dict(l=20, r=20, t=55, b=25),
            height=350
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


# ==================================================
# REPORTS
# ==================================================

elif page == "Reports":

    st.title("📄 Dataset Health Report")

    report = pd.DataFrame({
        "Metric": [
            "Total Records",
            "Total Columns",
            "Total Cells",
            "Missing Values",
            "Blank Cells",
            "Duplicate Rows",
            "Total Spelling Mistake Occurrences",
            "Unique Incorrect Words",
            "Suspicious Negative Values",
            "Numeric Anomalies",
            "Data Quality Score"
        ],
        "Result": [
            results["total_rows"],
            results["total_columns"],
            results["total_cells"],
            results["total_missing"],
            results["total_blank"],
            results["duplicate_rows"],
            total_spelling_occurrences,
            unique_spelling_words,
            results["total_suspicious"],
            total_anomalies,
            f"{results['score']} / 100"
        ]
    })

    st.dataframe(report, use_container_width=True)

    csv_report = report.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="⬇️ Download Health Report",
        data=csv_report,
        file_name="dataset_health_report.csv",
        mime="text/csv"
    )

    st.success("Your dataset health report is ready.")


# ==================================================
# AI ASSISTANT
# ==================================================

elif page == "AI Assistant":

    st.title("🤖 Dataset Doctor AI")

    st.caption(
        "Your personal dataset analysis assistant"
    )

    welcome_bg = "#172D49" if selected_theme == "Dark" else "#E8F0FC"
    welcome_text = "#FFFFFF" if selected_theme == "Dark" else "#172033"

    st.markdown(f"""
    <div style="
        background:{welcome_bg};
        padding:15px 18px;
        border-radius:13px;
        border:1px solid {border_color};
        margin-bottom:8px;
    ">
        <h3 style="color:{welcome_text};margin:0 0 5px 0;">
            Hello! I'm your Dataset Doctor.
        </h3>
        <p style="color:{welcome_text};margin:0;">
            Ask me about your dataset. You can type or speak your question.
            I'll explain the results and help you understand your data.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # LANGUAGE SELECTION

    language_col, status_col = st.columns([1, 2])

    with language_col:

        voice_language = st.selectbox(
            "Voice language",
            ["English", "Kannada"]
        )

    if voice_language == "Kannada":
        recognition_language = "kn-IN"
        speaker_language = "kn-IN"
    else:
        recognition_language = "en-US"
        speaker_language = "en-US"

    with status_col:

        st.caption(
            "The microphone converts your speech into text. "
            "The speaker button reads an assistant answer aloud."
        )

    # CURRENT DATASET INSIGHTS

    with st.expander("📊 Current Dataset Insights"):

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Rows With Detected Problems",
            len(problem_rows)
        )

        col2.metric(
            "Total Detected Issues",
            (
                results["total_missing"]
                + results["total_blank"]
                + results["duplicate_rows"]
                + total_spelling_occurrences
                + total_anomalies
            )
        )

        col3.metric(
            "Quality Score",
            f"{results['score']} / 100"
        )

        st.caption(
            "Issue categories can overlap, so the total is not a count "
            "of unique errors."
        )

        with st.expander("View problematic rows"):

            if problem_rows.empty:
                st.success("No problematic rows detected.")
            else:
                st.dataframe(
                    problem_rows,
                    use_container_width=True
                )

        with st.expander("View recommended actions"):

            for recommendation in get_recommendations(
                df,
                results,
                automatic_spelling_results,
                automatic_anomalies,
                problem_rows
            ):

                st.write(recommendation)

    st.markdown("---")

    # CHAT HISTORY

    st.subheader("💬 Conversation")

    if not st.session_state["assistant_messages"]:

        with st.chat_message("assistant"):

            welcome_message = (
                "Hello! I'm ready to help you analyse your dataset. "
                "Ask me something like: What are the biggest problems "
                "in my dataset?"
            )

            st.markdown(welcome_message)

            show_speaker_button(
                welcome_message,
                speaker_language,
                "welcome"
            )

    for index, message in enumerate(
        st.session_state["assistant_messages"]
    ):

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message["role"] == "assistant":

                show_speaker_button(
                    message["content"],
                    speaker_language,
                    f"answer_{index}"
                )

    # QUICK QUESTIONS

    with st.expander("💡 Try asking these questions"):

        example_questions = [
            "Give me a dataset summary",
            "What are the biggest problems in my dataset?",
            "Which rows have errors?",
            "How can I fix missing values?",
            "Show me duplicate records",
            "Suggest spelling corrections",
            "What should I fix first?",
            "Show numeric anomalies",
            "Is my dataset ready for machine learning?"
        ]

        example_cols = st.columns(3)

        for i, example in enumerate(example_questions):

            if example_cols[i % 3].button(
                example,
                key=f"assistant_example_{i}",
                use_container_width=True
            ):

                st.session_state["assistant_messages"].append({
                    "role": "user",
                    "content": example
                })

                answer = get_assistant_answer(
                    example,
                    df,
                    results,
                    automatic_spelling_results,
                    automatic_anomalies
                )

                st.session_state["assistant_messages"].append({
                    "role": "assistant",
                    "content": answer
                })

                st.rerun()

    st.markdown("---")

    # CHAT COMPOSER

    st.caption("Ask Dataset Doctor")

    with st.container(border=True):

        input_col, mic_col, send_col = st.columns(
            [0.72, 0.16, 0.12],
            vertical_alignment="center"
        )

        with input_col:

            typed_question = st.text_input(
                "Your question",
                placeholder="Ask anything about your dataset...",
                label_visibility="collapsed",
                key="assistant_text_input"
            )

        with mic_col:

            try:

                voice_question = speech_to_text(
                    language=recognition_language,
                    start_prompt="🎤",
                    stop_prompt="⏹",
                    just_once=True,
                    use_container_width=True,
                    key="dataset_doctor_chat_microphone"
                )

            except Exception as error:

                voice_question = None

                st.error(
                    f"Microphone error: {error}"
                )

        with send_col:

            send_clicked = st.button(
                "➤",
                key="assistant_send_button",
                use_container_width=True,
                help="Send your question"
            )

    # VOICE QUESTION PROCESSING

    if voice_question:

        voice_question = str(voice_question).strip()

        if (
            voice_question
            and voice_question
            != st.session_state["last_voice_question"]
        ):

            st.session_state["last_voice_question"] = voice_question

            st.session_state["assistant_messages"].append({
                "role": "user",
                "content": voice_question
            })

            answer = get_assistant_answer(
                voice_question,
                df,
                results,
                automatic_spelling_results,
                automatic_anomalies
            )

            st.session_state["assistant_messages"].append({
                "role": "assistant",
                "content": answer
            })

            st.rerun()

    # TEXT QUESTION PROCESSING

    if send_clicked:

        if typed_question.strip():

            st.session_state["assistant_messages"].append({
                "role": "user",
                "content": typed_question.strip()
            })

            answer = get_assistant_answer(
                typed_question.strip(),
                df,
                results,
                automatic_spelling_results,
                automatic_anomalies
            )

            st.session_state["assistant_messages"].append({
                "role": "assistant",
                "content": answer
            })

            st.rerun()

        else:

            st.warning("Please type a question or use the microphone.")

    # CLEAR CHAT

    st.markdown("---")

    if st.button(
        "🗑️ Clear Conversation",
        use_container_width=False
    ):

        st.session_state["assistant_messages"] = []
        st.session_state["last_voice_question"] = None

        st.rerun()
