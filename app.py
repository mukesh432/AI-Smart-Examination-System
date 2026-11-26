import streamlit as st
from streamlit_autorefresh import st_autorefresh
import random, json, re, io, time, subprocess, tempfile, sys, os
from datetime import datetime
from collections import Counter
import pandas as pd
import plotly.express as px
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

st.set_page_config(page_title="AI-Based Smart Online Examination and Assessment System", page_icon="🧠", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp, [data-testid="stAppViewContainer"] {background:#f3f6fc !important;color:#17233d !important;}
.block-container {max-width:1260px;padding-top:1.45rem;padding-bottom:3rem;}
h1,h2,h3,h4 {font-family:'Space Grotesk',sans-serif !important;color:#172b55 !important;}
p,li,label,.stMarkdown,[data-testid="stCaptionContainer"] {color:#344563 !important;}
.hero {background:linear-gradient(118deg,#123b8a 0%,#2563eb 48%,#6366f1 100%);padding:32px 36px;border-radius:22px;color:#fff;box-shadow:0 16px 38px #315ed52b;margin-bottom:24px;position:relative;overflow:hidden;}
.hero h1 {color:#fff !important;font-size:2.15rem;margin:0;letter-spacing:-.6px;}
.hero p {color:#eaf1ff !important;margin:9px 0 0;font-size:1rem;}
.pill {display:inline-block;padding:5px 12px;border-radius:30px;background:#ffffff24;color:#f4f7ff !important;font-size:.76rem;letter-spacing:.5px;margin-bottom:12px;}
.card {background:#fff;border:1px solid #e3eaf7;border-radius:18px;padding:20px 22px;box-shadow:0 7px 24px #24447c0c;}
.card h3 {color:#1c3470 !important;}
.card p,.smallmuted {color:#64748b !important;font-size:.9rem;}
div.stButton>button,div.stDownloadButton>button {border-radius:11px;font-weight:700;min-height:2.7rem;border:1px solid #cbd8ef;transition:all .15s ease;}
div.stButton>button[kind="primary"],div.stDownloadButton>button[kind="primary"] {background:linear-gradient(105deg,#2563eb,#4f46e5);color:#fff;border:0;box-shadow:0 5px 13px #315ed52c;}
div.stButton>button:hover,div.stDownloadButton>button:hover {border-color:#4f6fe8;color:#2449b8;}
div[data-testid="stMetric"] {background:#fff;padding:16px 18px;border:1px solid #e3eaf7;border-radius:16px;box-shadow:0 6px 18px #24447c0b;}
[data-testid="stMetricLabel"],[data-testid="stMetricValue"],[data-testid="stMetricDelta"] {color:#1b3264 !important;}
section[data-testid="stSidebar"] {background:linear-gradient(180deg,#e8efff 0%,#f5f7ff 100%) !important;border-right:1px solid #dce5f5;}
section[data-testid="stSidebar"] * {color:#1e3566 !important;}
section[data-testid="stSidebar"] input,section[data-testid="stSidebar"] textarea,
section[data-testid="stSidebar"] [data-baseweb="select"] > div {background:#fff !important;color:#17233d !important;border-color:#cbd8ef !important;border-radius:9px;}
section[data-testid="stSidebar"] [role="radiogroup"] label {background:#ffffffc9;border:1px solid #e0e8f7;border-radius:10px;padding:6px 9px;margin-bottom:5px;}
.stTextInput input,.stNumberInput input,.stTextArea textarea {background:#fff !important;color:#17233d !important;border:1px solid #cbd8ef !important;border-radius:9px;}
[data-baseweb="select"] * {color:#17233d !important;}
.stProgress>div>div>div>div {background:linear-gradient(90deg,#2563eb,#6366f1);}
div[data-testid="stExpander"] {background:#fff;border-radius:13px;border:1px solid #e1e9f7;}
div[data-testid="stAlert"] {border-radius:13px;}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

# Built-in question bank and template-based test generation; no API key required.
BANK = {
    "python": {
        "Basics": [
            ("Which symbol assigns a value to a variable in Python?", ["=", "==", "!=", "<="], "=", "A single equals sign performs assignment."),
            ("Which built-in type represents True or False?", ["int", "str", "bool", "tuple"], "bool", "The bool type represents Boolean values."),
            ("What is the result of len('streamlit')?", ["8", "9", "10", "Error"], "9", "The word streamlit contains nine characters."),
            ("Which keyword defines a function in Python?", ["func", "define", "def", "function"], "def", "Python function definitions begin with def.")
        ],
        "Loops": [
            ("Which keyword skips the rest of the current loop iteration?", ["break", "continue", "pass", "stop"], "continue", "continue moves to the next iteration."),
            ("What values are produced by list(range(3))?", ["[1,2,3]", "[0,1,2]", "[0,1,2,3]", "[3]"], "[0,1,2]", "range(3) starts at zero and excludes three."),
            ("Which loop is commonly used to iterate over a list?", ["for", "switch", "repeat-until", "case"], "for", "A for loop iterates over items in an iterable.")
        ]
    },
    "dbms": {"Basics": [
        ("Which key uniquely identifies each row in a relational table?", ["Foreign key", "Primary key", "Candidate view", "Index key"], "Primary key", "A primary key uniquely identifies a row."),
        ("Which SQL command retrieves records?", ["SELECT", "UPDATE", "ALTER", "DROP"], "SELECT", "SELECT is used to retrieve data."),
        ("Which clause filters rows before grouping?", ["HAVING", "WHERE", "ORDER BY", "GROUP BY"], "WHERE", "WHERE filters rows before grouping.")
    ]},
    "java": {"Basics": [
        ("Which keyword creates an object in Java?", ["new", "class", "this", "void"], "new", "The new operator creates an object."),
        ("Which is the standard Java program entry method name?", ["start", "run", "main", "init"], "main", "Java applications commonly begin in main."),
        ("Which primitive type stores a whole number?", ["boolean", "int", "char", "float"], "int", "int is Java's common 32-bit integer type.")
    ]},
    "operating system": {"Basics": [
        ("Which component manages processes and hardware resources?", ["Compiler", "Operating system", "Browser", "Text editor"], "Operating system", "The OS manages system resources and processes."),
        ("Which scheduling algorithm uses a time quantum?", ["FCFS", "Round Robin", "SJF", "Priority"], "Round Robin", "Round Robin assigns each process a time slice."),
        ("Which is one of the Coffman conditions for deadlock?", ["Circular wait", "Compilation", "Encryption", "Compression"], "Circular wait", "Circular wait is one of the four deadlock conditions.")
    ]},
    "computer networks": {"Basics": [
        ("Which transport protocol is connection-oriented?", ["UDP", "IP", "TCP", "DNS"], "TCP", "TCP establishes a connection and provides reliable delivery."),
        ("Which device forwards packets between networks?", ["Hub", "Router", "Repeater", "Modem only"], "Router", "Routers forward packets between networks."),
        ("What does DNS primarily do?", ["Encrypt files", "Resolve domain names to IP addresses", "Assign MAC addresses", "Compress packets"], "Resolve domain names to IP addresses", "DNS resolves names into IP addresses.")
    ]}
}

def clean_json(raw):
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.I)
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw)

def offline_questions(subject, topic, count, formats):
    key = subject.lower()
    pool = []
    for k, groups in BANK.items():
        if k in key or key in k:
            if topic.lower() in ["basics", "general", "introduction"]:
                pool = [x for group in groups.values() for x in group]
            else:
                pool = [x for name, group in groups.items() if topic.lower() in name.lower() or name.lower() in topic.lower() for x in group]
                if not pool:
                    pool = [x for group in groups.values() for x in group]
            break
    if not pool:
        pool = [
            (f"What is a good first step when learning {topic} in {subject}?", ["Understand the fundamentals", "Skip all examples", "Avoid practice", "Memorize random terms"], "Understand the fundamentals", "Foundational understanding makes advanced topics easier."),
            (f"Why are practical examples useful for {topic}?", ["They connect theory with application", "They remove the need for concepts", "They guarantee full marks", "They replace all revision"], "They connect theory with application", "Examples connect abstract concepts with real use."),
            (f"What helps reinforce learning in {topic}?", ["Practice and review", "Avoiding feedback", "Skipping exercises", "Reading only headings"], "Practice and review", "Practice and review help consolidate learning.")
        ]
    random.shuffle(pool)
    questions = []
    for i in range(count):
        typ = formats[i % len(formats)]
        base = pool[i % len(pool)]
        if typ == "MCQ":
            q, opts, ans, exp = base
            questions.append({"type": typ, "question": q, "options": opts, "answer": ans, "explanation": exp})
        elif typ == "True / False":
            truth = i % 2 == 0
            statement = f"Practising examples can help reinforce learning in {topic}." if truth else f"Practising examples is never useful when learning {topic}."
            questions.append({"type": typ, "question": statement, "options": ["True", "False"], "answer": "True" if truth else "False", "explanation": f"Practice supports learning and helps identify gaps in understanding {topic}."})
        elif typ == "Fill in the blank":
            questions.append({"type": typ, "question": f"A useful way to learn {topic} is to _____ concepts through practice.", "options": [], "answer": "apply", "explanation": "Applying concepts through practice helps reinforce understanding."})
        else:
            pairs = [["Concept", "Core idea"], ["Practice", "Skill building"], ["Review", "Retention"]]
            questions.append({"type": typ, "question": f"Match each learning term related to {topic} with its description.", "options": [], "pairs": pairs, "answer": {a:b for a,b in pairs}, "explanation": "Each term is paired with its corresponding description."})
    return questions

def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", str(s).lower()).strip()

def evaluate(q, answer):
    typ = q["type"]
    expected = q["answer"]
    if typ == "Matching":
        return bool(answer) and all(answer.get(k) == v for k, v in expected.items())
    if typ == "Fill in the blank":
        return norm(answer) == norm(expected)
    return answer == expected

def make_pdf(meta, score, total, pct, rows, duration_used):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=38, leftMargin=38, topMargin=38, bottomMargin=38)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], alignment=TA_CENTER, textColor=colors.HexColor("#243b80"), fontSize=20, spaceAfter=12))
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=11))
    story = [Paragraph("AI-Based Smart Online Examination and Assessment System — Result Report", styles["ReportTitle"]),
             Paragraph(f"<b>Student:</b> {meta['student']} &nbsp;&nbsp; <b>Subject:</b> {meta['subject']} &nbsp;&nbsp; <b>Topic:</b> {meta['topic']}", styles["BodyText"]),
             Spacer(1,8),
             Paragraph(f"<b>Difficulty:</b> {meta['difficulty']} &nbsp;&nbsp; <b>Date:</b> {meta['date']} &nbsp;&nbsp; <b>Duration used:</b> {duration_used}", styles["BodyText"]),
             Spacer(1,12),
             Paragraph(f"<b>Score:</b> {score}/{total} &nbsp;&nbsp; <b>Percentage:</b> {pct}% &nbsp;&nbsp; <b>Status:</b> {'PASS' if pct >= 40 else 'NEEDS IMPROVEMENT'}", styles["Heading2"]),
             Spacer(1,12)]
    data = [["#", "Question", "Type", "Your answer", "Correct answer", "Result"]]
    for i, r in enumerate(rows, 1):
        data.append([str(i), Paragraph(r["Question"][:180], styles["Small"]), r["Type"], Paragraph(str(r["Your answer"])[:100], styles["Small"]), Paragraph(str(r["Correct answer"])[:100], styles["Small"]), r["Result"]])
    table = Table(data, repeatRows=1, colWidths=[22,170,62,92,100,52])
    table.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#263d80")),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),7),
        ("GRID",(0,0),(-1,-1),.35,colors.HexColor("#d8deed")),("VALIGN",(0,0),(-1,-1),"TOP"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f3f6fc")]),("PADDING",(0,0),(-1,-1),5)
    ]))
    story += [table, Spacer(1,12), Paragraph("<b>Review notes:</b> Review incorrect answers and revisit the related topic before attempting another test.", styles["BodyText"])]
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()

if "questions" not in st.session_state: st.session_state.questions = None
if "answers" not in st.session_state: st.session_state.answers = {}
if "submitted" not in st.session_state: st.session_state.submitted = False
if "started_at" not in st.session_state: st.session_state.started_at = None
if "history" not in st.session_state: st.session_state.history = []

st.markdown('<div class="hero"><span class="pill">SMART LEARNING • SMART ASSESSMENT</span><h1>🧠 AI-Based Smart Online Examination and Assessment System</h1><p>Generate topic-wise tests, assess your knowledge and discover what to improve next.</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🧭 Workspace")
    workspace = st.radio("Choose workspace", ["Knowledge Assessment", "Coding & Debugging Lab"], index=0)
    st.markdown("---")
    st.markdown("## ⚙️ Test Builder")
    student = st.text_input("Student name", "Student")
    subject = st.selectbox("Subject", ["Python", "DBMS", "Java", "Operating System", "Computer Networks", "Data Science", "Other"])
    if subject == "Other":
        subject = st.text_input("Enter subject name", "Artificial Intelligence")
    topic = st.text_input("Topic / Chapter", "Basics")
    difficulty = st.select_slider("Difficulty", ["Easy", "Medium", "Hard"], value="Medium")
    count = st.slider("Number of questions", 4, 20, 8)
    duration = st.slider("Time limit (minutes)", 1, 60, 10)
    formats = st.multiselect("Question formats", ["MCQ", "Matching", "Fill in the blank", "True / False"], default=["MCQ", "Matching", "Fill in the blank", "True / False"])
    generate = st.button("✨ Generate new test", type="primary", use_container_width=True)
    st.markdown("---")
    st.caption("No API key required. Tests are created from the built-in topic bank and smart question templates.")

if generate:
    if not formats:
        st.error("Please select at least one question format.")
    else:
        with st.spinner("Generating your question paper..."):
            qs = offline_questions(subject, topic, count, formats)
            st.session_state.questions = qs
            st.session_state.answers = {}
            st.session_state.submitted = False
            st.session_state.started_at = time.time()
            st.session_state.meta = {"student": student, "subject": subject, "topic": topic, "difficulty": difficulty, "date": datetime.now().strftime("%d %b %Y, %I:%M %p"), "duration": duration, "count": len(qs)}
            st.session_state.deadline = time.time() + duration * 60
            st.rerun()

if st.session_state.questions and not st.session_state.submitted:
    qs = st.session_state.questions
    meta = st.session_state.meta
    remaining = max(0, int(st.session_state.deadline - time.time()))
    mins, secs = divmod(remaining, 60)
    # Trigger a Streamlit rerun every second so the countdown and timeout are enforced.
    st_autorefresh(interval=1000, key="exam_countdown")
    if remaining <= 0:
        captured = {}
        for i, q in enumerate(qs):
            if q["type"] in ["MCQ", "True / False", "Fill in the blank"]:
                captured[i] = st.session_state.get(f"answer_{i}")
            else:
                pairs = q.get("pairs", [["Concept","Core idea"],["Practice","Skill building"],["Review","Retention"]])
                captured[i] = {left: st.session_state.get(f"match_{i}_{j}") for j, (left, right) in enumerate(pairs)}
        st.session_state.answers = captured
        st.session_state.submitted = True
        st.session_state.auto_submitted = True
        st.rerun()
    top1, top2, top3 = st.columns([2,1,1])
    with top1:
        st.markdown(f"### 📝 {meta['subject']} · {meta['topic']}")
        st.caption(f"{meta['difficulty']} level • {len(qs)} questions • Candidate: {meta['student']}")
    with top2:
        st.metric("⏱️ Time remaining", f"{mins:02d}:{secs:02d}")
    with top3:
        st.metric("Questions", f"{len(qs)}")
    st.progress(remaining / (duration * 60))
    st.warning("Your test will be submitted automatically when the timer reaches zero.")
    with st.form("exam_form", clear_on_submit=False):
        local_answers = {}
        for i, q in enumerate(qs):
            typ = q["type"]
            st.markdown(f"**Question {i+1} of {len(qs)} · {typ}**")
            st.markdown(q["question"])
            if typ == "MCQ":
                local_answers[i] = st.radio("Select one answer", q.get("options", []), key=f"answer_{i}", index=None)
            elif typ == "True / False":
                local_answers[i] = st.radio("Choose True or False", ["True", "False"], key=f"answer_{i}", index=None)
            elif typ == "Fill in the blank":
                local_answers[i] = st.text_input("Your answer", key=f"answer_{i}")
            else:
                pairs = q.get("pairs", [["Concept","Core idea"],["Practice","Skill building"],["Review","Retention"]])
                rights = [p[1] for p in pairs]
                match_answer = {}
                for j, pair in enumerate(pairs):
                    c1,c2 = st.columns([1,2])
                    c1.write(f"**{pair[0]}**")
                    match_answer[pair[0]] = c2.selectbox(f"Choose match for {pair[0]}", rights, key=f"match_{i}_{j}", index=None)
                local_answers[i] = match_answer
            st.divider()
        submitted = st.form_submit_button("Submit test & view result", type="primary", use_container_width=True)
    if submitted:
        st.session_state.answers = local_answers
        st.session_state.submitted = True
        st.session_state.auto_submitted = False
        st.rerun()

if st.session_state.questions and st.session_state.submitted:
    qs = st.session_state.questions
    meta = st.session_state.meta
    answers = st.session_state.answers
    score = 0
    rows = []
    for i,q in enumerate(qs):
        given = answers.get(i)
        ok = evaluate(q, given)
        score += int(ok)
        rows.append({"Question": q["question"], "Type": q["type"], "Your answer": str(given) if given not in [None, ""] else "Not answered", "Correct answer": json.dumps(q["answer"], ensure_ascii=False) if isinstance(q["answer"], dict) else str(q["answer"]), "Result": "Correct" if ok else "Incorrect", "Explanation": q.get("explanation","")})
    total = len(qs)
    pct = round(score / total * 100, 1) if total else 0
    elapsed = max(0, int(time.time() - st.session_state.started_at))
    used = f"{elapsed//60}m {elapsed%60}s"
    st.success("Time is up — your test was auto-submitted." if st.session_state.get("auto_submitted") else "Test submitted successfully!")
    st.markdown("## 📊 Your Result")
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("Score", f"{score}/{total}")
    m2.metric("Percentage", f"{pct}%")
    m3.metric("Correct", score)
    m4.metric("Incorrect", total-score)
    st.progress(pct/100)
    st.markdown(f"**Candidate:** {meta['student']} &nbsp; · &nbsp; **Subject:** {meta['subject']} &nbsp; · &nbsp; **Topic:** {meta['topic']} &nbsp; · &nbsp; **Time used:** {used}")
    result_df = pd.DataFrame([{"Status":"Correct","Count":score},{"Status":"Incorrect","Count":total-score}])
    col1,col2 = st.columns([1,1])
    with col1:
        st.plotly_chart(px.pie(result_df, names="Status", values="Count", hole=.62, title="Answer accuracy"), use_container_width=True)
    with col2:
        st.plotly_chart(px.bar(result_df, x="Status", y="Count", color="Status", title="Correct vs incorrect"), use_container_width=True)
    st.markdown("### 🎯 AI Performance Insights")
    if pct >= 80:
        st.success(f"Strong performance! You have a good grasp of {meta['topic']}. Try a harder test or a new chapter.")
    elif pct >= 50:
        st.info(f"Good start. Review the explanations for incorrect answers, then retake a medium-level test on {meta['topic']}.")
    else:
        st.warning(f"More practice is recommended. Revisit the fundamentals of {meta['topic']} and try an easier test.")
    wrong = [r for r in rows if r["Result"] == "Incorrect"]
    st.write(f"- Questions attempted correctly: **{score}** out of **{total}**.")
    st.write(f"- Questions to review: **{len(wrong)}**.")
    st.write(f"- Recommended next step: revise the explanations below and practise the same topic again.")
    st.markdown("### 📚 Detailed answer review")
    for i,r in enumerate(rows,1):
        with st.expander(f"Q{i}. {r['Result']} · {r['Type']}"):
            st.write(r["Question"])
            st.write("**Your answer:**", r["Your answer"])
            st.write("**Correct answer:**", r["Correct answer"])
            st.write("**Explanation:**", r["Explanation"])
    report = {"student":meta["student"],"subject":meta["subject"],"topic":meta["topic"],"difficulty":meta["difficulty"],"score":score,"total":total,"percentage":pct,"date":meta["date"],"duration_used":used,"answers":rows}
    st.download_button("⬇️ Download JSON data", json.dumps(report, indent=2, ensure_ascii=False), file_name="exam_result.json", mime="application/json")
    csv_buf = pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig")
    st.download_button("⬇️ Download CSV answer report", csv_buf, file_name="answer_report.csv", mime="text/csv")
    pdf_bytes = make_pdf(meta, score, total, pct, rows, used)
    st.download_button("📄 Download PDF result report", pdf_bytes, file_name="AI_Exam_Result_Report.pdf", mime="application/pdf", type="primary")
    if st.button("🔄 Create another test", type="secondary"):
        for k in ["questions","answers","submitted","started_at","deadline","meta","auto_submitted"]:
            st.session_state.pop(k, None)
        st.rerun()
elif not st.session_state.questions:
    st.markdown("## Start with a topic")
    st.markdown('<div class="card"><h3>✨ Your AI-generated test, in minutes</h3><p class="smallmuted">Choose a subject and chapter from the left panel, select question types and generate a test. Submit it to see your score, answer explanations and downloadable PDF report.</p></div>', unsafe_allow_html=True)
    a,b,c = st.columns(3)
    a.metric("Question formats", "4")
    b.metric("Difficulty levels", "3")
    c.metric("Report formats", "PDF · CSV · JSON")

