from __future__ import annotations

from collections import Counter
from io import BytesIO
import re
import zipfile
import xml.etree.ElementTree as ET

import streamlit as st
from pypdf import PdfReader


MAX_FILE_BYTES = 5 * 1024 * 1024
DOCX_TEXT_LIMIT = 12 * 1024 * 1024
WORD_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9][A-Za-z0-9+#./-]{0,39}")
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d ().-]{7,}\d)(?!\w)")

STOP_WORDS = {
    "a", "about", "above", "across", "after", "all", "an", "and", "are", "as", "at",
    "be", "because", "been", "before", "being", "below", "between", "both", "but", "by",
    "can", "candidate", "could", "during", "each", "for", "from", "further", "had", "has",
    "have", "he", "her", "here", "him", "his", "how", "i", "if", "in", "into", "is", "it",
    "its", "job", "me", "more", "most", "must", "my", "no", "of", "on", "or", "our", "out",
    "over", "please", "role", "she", "should", "so", "some", "such", "than", "that", "the",
    "their", "them", "then", "there", "these", "they", "this", "those", "through", "to", "under",
    "up", "us", "very", "was", "we", "were", "what", "when", "where", "which", "while", "who",
    "will", "with", "would", "you", "your", "years", "year", "work", "working", "experience",
    "required", "requirements", "preferred", "responsibilities", "responsibility", "including", "ability",
}

SECTION_HEADINGS = {
    "Summary": ("summary", "professional summary", "profile", "objective", "about me"),
    "Experience": ("experience", "work experience", "professional experience", "employment history"),
    "Education": ("education", "academic background", "academic qualifications"),
    "Skills": ("skills", "technical skills", "core competencies", "competencies"),
    "Projects": ("projects", "selected projects", "project experience"),
    "Certifications": ("certifications", "certificates", "licenses"),
}

ACTION_VERBS = {
    "built", "created", "delivered", "designed", "developed", "drove", "implemented", "improved",
    "increased", "launched", "led", "managed", "optimized", "organized", "reduced", "resolved",
    "streamlined", "trained", "automated", "analyzed", "coordinated", "established", "generated",
    "mentored", "negotiated", "produced", "restructured", "scaled", "tested", "transformed",
}


def tokenize(text: str, *, remove_stop_words: bool = False) -> list[str]:
    words = [match.group(0).lower().strip("-./") for match in WORD_RE.finditer(text)]
    return [
        word for word in words
        if word and (not remove_stop_words or word not in STOP_WORDS)
    ]


def extract_pdf(data: bytes) -> str:
    if not data.startswith(b"%PDF-"):
        raise ValueError("That file does not have a valid PDF signature.")
    try:
        reader = PdfReader(BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported. Please choose an unlocked PDF.")
        parts = [page.extract_text() or "" for page in reader.pages]
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The PDF could not be read. It may be damaged or image-only.") from exc
    return "\n".join(part for part in parts if part.strip()).strip()


def extract_docx(data: bytes) -> str:
    if not data.startswith(b"PK\x03\x04"):
        raise ValueError("That file does not have a valid DOCX signature.")
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            document_info = archive.getinfo("word/document.xml")
            if document_info.file_size > DOCX_TEXT_LIMIT:
                raise ValueError("The DOCX document is too large to process safely.")
            xml_data = archive.read("word/document.xml")
        root = ET.fromstring(xml_data)
    except ValueError:
        raise
    except (KeyError, zipfile.BadZipFile, ET.ParseError, OSError) as exc:
        raise ValueError("The DOCX file could not be read or is damaged.") from exc

    word_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paragraphs: list[str] = []
    for paragraph in root.iter(f"{word_ns}p"):
        text = "".join(node.text or "" for node in paragraph.iter(f"{word_ns}t"))
        if text.strip():
            paragraphs.append(text)
    return "\n".join(paragraphs).strip()


def read_resume(filename: str, data: bytes) -> str:
    if not data:
        raise ValueError("The selected file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("The file is larger than the 5 MB limit.")

    extension = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if extension == "pdf":
        text = extract_pdf(data)
    elif extension == "docx":
        text = extract_docx(data)
    else:
        raise ValueError("Choose a PDF or DOCX file. Legacy DOC and other formats are not supported.")

    if not text.strip():
        raise ValueError("No selectable text was found. Scanned/image-only PDFs are not supported.")
    return text


def find_sections(resume_text: str) -> dict[str, bool]:
    lines = [re.sub(r"[^a-z0-9 ]", " ", line.lower()).strip() for line in resume_text.splitlines()]
    lines = [re.sub(r"\s+", " ", line) for line in lines if line]
    return {
        label: any(
            line == heading or line.startswith(heading + " ")
            for line in lines
            for heading in headings
        )
        for label, headings in SECTION_HEADINGS.items()
    }


def jd_keywords(job_description: str, limit: int = 20) -> list[str]:
    tokens = tokenize(job_description, remove_stop_words=True)
    counts = Counter(tokens)
    first_seen = {word: tokens.index(word) for word in counts}
    return sorted(counts, key=lambda word: (-counts[word], first_seen[word], word))[:limit]


def analyze_resume(resume_text: str, job_description: str) -> dict:
    all_tokens = tokenize(resume_text)
    resume_words = set(all_tokens)
    word_count = len(all_tokens)
    sections = find_sections(resume_text)
    jd_terms = jd_keywords(job_description) if job_description.strip() else []
    matched = [term for term in jd_terms if term in resume_words]
    missing = [term for term in jd_terms if term not in resume_words]

    email_found = bool(EMAIL_RE.search(resume_text))
    phone_found = bool(PHONE_RE.search(resume_text))
    bullet_lines = sum(
        1 for line in resume_text.splitlines()
        if re.match(r"^\s*(?:[-*•▪]|\d+[.)])\s+\S", line)
    )
    action_count = len(set(all_tokens) & ACTION_VERBS)
    measured_lines = sum(1 for line in resume_text.splitlines() if re.search(r"\d|%|\$", line))

    section_count = sum(sections.values())
    contact_score = (3 if email_found else 0) + (3 if phone_found else 0)
    section_structure_score = min(10, section_count * 2)
    length_score = 4 if 250 <= word_count <= 1200 else 2 if 150 <= word_count <= 1500 else 0
    line_structure_score = min(8, 2 + min(6, len(resume_text.splitlines()) // 4))
    structure_score = min(25, contact_score + section_structure_score + length_score + line_structure_score)

    keyword_match_pct = round((len(matched) / len(jd_terms) * 100) if jd_terms else 0)
    keyword_score = round(35 * keyword_match_pct / 100) if jd_terms else 18

    content_score = min(6, action_count) + min(6, measured_lines * 2) + min(4, bullet_lines) + (4 if word_count >= 150 else 0)
    coverage_score = (
        (4 if sections["Experience"] else 0)
        + (4 if sections["Education"] else 0)
        + (4 if sections["Skills"] else 0)
        + (3 if sections["Summary"] else 0)
        + (3 if sections["Projects"] else 0)
        + (2 if sections["Certifications"] else 0)
    )
    overall = min(100, structure_score + keyword_score + content_score + coverage_score)

    recommendations: list[str] = []
    if not email_found:
        recommendations.append("Add a clearly labeled email address to your contact section.")
    if not phone_found:
        recommendations.append("Add a phone number if employers should contact you by phone.")
    for section, exists in sections.items():
        if not exists and section in ("Experience", "Education", "Skills", "Summary"):
            recommendations.append(f"Add a clearly labeled {section} section if it applies to your background.")
    if jd_terms and missing:
        recommendations.append("If accurate, reflect relevant job-description terms where you demonstrate those skills.")
    if measured_lines < 2:
        recommendations.append("Add measurable outcomes where possible, such as time saved, scale, or percentage change.")
    if bullet_lines < 3:
        recommendations.append("Use concise bullet points to make responsibilities and outcomes easier to scan.")
    if not jd_terms:
        recommendations.append("Paste a job description for a more useful keyword-match estimate.")
    if not recommendations:
        recommendations.append("Keep the resume tailored to the role and make each achievement specific and easy to verify.")

    return {
        "score": overall,
        "structure_score": structure_score,
        "keyword_score": keyword_score,
        "content_score": content_score,
        "coverage_score": coverage_score,
        "keyword_match_pct": keyword_match_pct,
        "matched_terms": matched,
        "missing_terms": missing,
        "sections": sections,
        "word_count": word_count,
        "recommendations": recommendations[:8],
        "has_job_description": bool(jd_terms),
    }


def clear_current_data(generation: int) -> None:
    for key in ("analysis_result", f"resume_upload_{generation}", f"job_description_{generation}"):
        st.session_state.pop(key, None)
    st.session_state["input_generation"] = generation + 1


def show_results(result: dict) -> None:
    st.subheader("Your estimate")
    st.metric("ATS estimate", f"{result['score']} / 100")
    st.progress(result["score"] / 100)
    st.caption("This is a transparent heuristic, not a prediction of any employer's ATS result.")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Structure", f"{result['structure_score']} / 25")
    col2.metric("JD terms", f"{result['keyword_score']} / 35")
    col3.metric("Content evidence", f"{result['content_score']} / 20")
    col4.metric("Section coverage", f"{result['coverage_score']} / 20")
    st.caption(f"Resume length: about {result['word_count']} words.")

    if result["has_job_description"]:
        st.markdown(f"**Job-description keyword match:** {result['keyword_match_pct']}%")
        matched_col, missing_col = st.columns(2)
        with matched_col:
            st.markdown("**Matched terms**")
            st.write(", ".join(result["matched_terms"]) if result["matched_terms"] else "No terms matched from the sampled list.")
        with missing_col:
            st.markdown("**Terms not found**")
            st.write(", ".join(result["missing_terms"]) if result["missing_terms"] else "All sampled terms appeared in the resume text.")
    else:
        st.info("No job description was provided, so the keyword component uses a neutral baseline.")

    st.markdown("### Suggestions")
    for item in result["recommendations"]:
        st.markdown(f"- {item}")


def main() -> None:
    st.set_page_config(page_title="Resume ATS Checker", page_icon="📄", layout="wide")
    st.title("📄 Resume ATS Checker")
    st.write("Compare a resume with a job description and get practical, rule-based feedback.")
    st.info(
        "Files are sent to the server running this app and processed in memory for your session. "
        "When hosted on Streamlit Community Cloud, that server is remote. This app does not save "
        "or export your files; avoid uploading documents you do not want sent to the host."
    )

    generation = st.session_state.setdefault("input_generation", 0)
    if st.button("Clear current data"):
        clear_current_data(generation)
        st.rerun()

    with st.form("resume_check_form", clear_on_submit=False):
        uploaded = st.file_uploader(
            "Resume file (PDF or DOCX, maximum 5 MB)",
            type=["pdf", "docx"],
            key=f"resume_upload_{generation}",
        )
        job_description = st.text_area(
            "Job description (optional)",
            height=220,
            placeholder="Paste the job description here for a targeted keyword comparison.",
            key=f"job_description_{generation}",
        )
        submitted = st.form_submit_button("Analyze resume", type="primary")

    if submitted:
        st.session_state.pop("analysis_result", None)
        if uploaded is None:
            st.error("Choose a PDF or DOCX resume first.")
        else:
            with st.spinner("Reading the resume in memory…"):
                try:
                    resume_text = read_resume(uploaded.name, uploaded.getvalue())
                    result = analyze_resume(resume_text, job_description)
                    del resume_text
                    st.session_state["analysis_result"] = result
                except ValueError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("The resume could not be analyzed. Check the file and try again.")

    result = st.session_state.get("analysis_result")
    if result:
        st.divider()
        show_results(result)

    st.caption("Supported files: selectable-text PDF and DOCX. Scanned PDFs and legacy DOC files are not supported.")


if __name__ == "__main__":
    main()
