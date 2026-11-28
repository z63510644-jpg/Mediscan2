import streamlit as st
import pandas as pd
from analysis import analyze_lab_values
from medical_rules import LAB_RULES

st.set_page_config(page_title="MediNova", page_icon="✚", layout="wide", initial_sidebar_state="collapsed")

# ---- Visual identity: charcoal dashboard, lime accent, electric blue ----
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Cairo:wght@400;500;600;700;800&display=swap');
:root { --ink:#111214; --panel:#1b1c1f; --panel2:#24262a; --muted:#a8abb2; --lime:#caff35; --blue:#3268f5; --paper:#eef0f5; }
.stApp { background:var(--paper); color:var(--ink); font-family:'DM Sans','Cairo',sans-serif; }
.block-container { max-width:1180px; padding:1.5rem 1.2rem 3rem; }
header[data-testid="stHeader"] { background:transparent; }
h1,h2,h3,p,label,span,div { font-family:'DM Sans','Cairo',sans-serif; }
h1 {font-size:2rem!important;font-weight:800!important;letter-spacing:-.04em;color:#111!important}
h2,h3 {font-weight:750!important;color:#151619!important}
.brandbar {background:#111214;color:white;border-radius:22px;padding:18px 22px;display:flex;align-items:center;justify-content:space-between;margin-bottom:22px;box-shadow:0 12px 30px #17191d18}
.brandname {font-size:1.35rem;font-weight:800;letter-spacing:-.04em}
.brandtag {font-size:.78rem;color:#a8abb2;margin-top:2px}
.brandmark {background:var(--lime);color:#111;border-radius:12px;padding:8px 12px;font-weight:900;margin-right:10px}
.eyebrow {font-size:.75rem;letter-spacing:.12em;text-transform:uppercase;color:#737780;font-weight:800}
.hero {background:#111214;color:#fff;border-radius:26px;padding:26px 28px;margin:12px 0 22px}
.hero h2 {color:#fff!important;margin:5px 0 6px;font-size:1.65rem}
.hero p {color:#b9bbc1;margin:0}
.stepper {display:flex;gap:10px;margin:14px 0 24px}
.step {flex:1;border-radius:14px;padding:11px 14px;background:#dfe2e9;color:#626670;font-weight:700;font-size:.88rem}
.step.active {background:#111214;color:var(--lime)}
.step.done {background:#dff6a5;color:#26320d}
div[data-testid="stVerticalBlockBorderWrapper"] {border-radius:20px!important;border:1px solid #e1e3e9!important;background:#fff}
div[data-testid="stForm"] {background:white;border:1px solid #e1e3e9;border-radius:22px;padding:20px}
.stTextInput input,.stNumberInput input,.stSelectbox div[data-baseweb="select"],.stMultiSelect div[data-baseweb="select"] {border-radius:12px!important}
.stButton>button,.stFormSubmitButton>button {border:0!important;border-radius:14px!important;min-height:46px;font-weight:800!important;background:#caff35!important;color:#111214!important;transition:all .16s ease;box-shadow:0 5px 14px #caff3538}
.stButton>button:hover,.stFormSubmitButton>button:hover {transform:translateY(-2px);box-shadow:0 8px 18px #caff3555}
.stRadio [role="radiogroup"] {gap:9px;flex-wrap:wrap}
.stRadio [role="radio"] {background:white;border:1px solid #dfe2e8;border-radius:13px;padding:10px 15px}
.stRadio [role="radio"][aria-checked="true"] {background:#111214;border-color:#111214;color:white}
div[data-testid="stAlert"] {border-radius:16px}
div[data-testid="stMetric"] {background:#1b1c1f;color:white;border-radius:18px;padding:15px;border:0}
div[data-testid="stMetric"] label,div[data-testid="stMetric"] [data-testid="stMetricValue"] {color:white}
.result-dark {background:#111214;color:white;border-radius:22px;padding:22px 24px;margin:10px 0 18px}
.result-dark .small {color:#b9bbc1;font-size:.8rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.result-dark .pattern {font-size:1.35rem;font-weight:800;color:#caff35;margin-top:8px}
div[data-testid="stDataFrame"] {border-radius:15px;overflow:hidden}
footer {visibility:hidden}
@media(max-width:700px) {
 .block-container {padding:1rem .7rem 2rem}
 .hero {padding:20px;border-radius:20px}
 .hero h2 {font-size:1.35rem}
 .brandbar {padding:15px 16px}
 .step {font-size:.72rem;padding:9px 8px}
}
</style>
""", unsafe_allow_html=True)

AR = {
    "Blood Disorders":"أمراض الدم", "Diabetes":"السكري", "Kidney Disorders":"أمراض الكلى",
    "Thyroid Disorders":"الغدة الدرقية", "Patient information":"بيانات المريض",
    "Patient name":"اسم المريض", "Age":"العمر", "Sex":"النوع", "Male":"ذكر",
    "Female":"أنثى", "Other / not specified":"آخر / غير محدد", "Symptoms":"الأعراض",
    "Fatigue":"إرهاق", "Dizziness":"دوخة", "Increased thirst":"عطش زائد",
    "Frequent urination":"كثرة التبول", "Swelling":"تورم", "Weight changes":"تغير الوزن",
    "Headache":"صداع", "Weakness":"ضعف", "Palpitations":"خفقان",
    "Manual entry":"إدخال البيانات يدويًا", "Try demo data":"تجربة بيانات تجريبية",
    "Laboratory results":"نتائج التحاليل", "Analyze results":"تحليل النتائج",
    "Results":"النتائج", "Possible pattern":"النمط المرضي المحتمل",
    "Entered values":"القيم المدخلة", "Recommendations":"التوصيات",
    "Input data":"إدخال البيانات", "Analysis report":"تقرير التحليل",
    "Back to data":"العودة للبيانات", "Start new analysis":"تحليل جديد",
    "Demo data loaded":"تم تحميل البيانات التجريبية. يمكنك تعديلها قبل التحليل.",
    "Choose how to enter data":"اختر طريقة إدخال البيانات",
    "Choose a specialty":"اختر التخصص",
    "Educational demo only":"نسخة تعليمية تجريبية فقط",
}
def tr(s):
    return AR.get(s, s) if st.session_state.get("language") == "العربية" else s

if "page" not in st.session_state: st.session_state.page = "input"
if "report" not in st.session_state: st.session_state.report = None
if "mode" not in st.session_state: st.session_state.mode = "Manual entry"
if "specialty" not in st.session_state: st.session_state.specialty = list(LAB_RULES)[0]

st.markdown("""
<div class="brandbar">
 <div><span class="brandmark">✚</span><span class="brandname">MediNova</span>
 <div class="brandtag">SMART HEALTHCARE INSIGHTS</div></div>
 <div style="color:#caff35;font-weight:800;font-size:.8rem">PATIENT DASHBOARD</div>
</div>
""", unsafe_allow_html=True)

lang_col, spacer_col = st.columns([1,4])
with lang_col:
    st.selectbox("Language / اللغة", ["English", "العربية"], key="language")

step1, step2 = st.columns(2)
with step1:
    st.markdown(f'<div class="step {"active" if st.session_state.page=="input" else "done"}">01　{tr("Input data")}</div>', unsafe_allow_html=True)
with step2:
    st.markdown(f'<div class="step {"active" if st.session_state.page=="results" else ""}">02　{tr("Analysis report")}</div>', unsafe_allow_html=True)

if st.session_state.page == "input":
    st.markdown(f'<div class="hero"><div class="eyebrow" style="color:#caff35">MEDINOVA / HEALTH ANALYTICS</div><h2>{tr("Patient information")}</h2><p>Enter laboratory results or explore the platform using sample data.</p></div>', unsafe_allow_html=True)
    st.markdown(f"**{tr('Choose a specialty')}**")
    specialty_names = list(LAB_RULES.keys())
    specialty = st.radio("Specialty / التخصص", specialty_names, index=specialty_names.index(st.session_state.specialty),
                         format_func=tr, horizontal=True, label_visibility="collapsed", key="specialty_choice")
    st.session_state.specialty = specialty

    st.markdown(f"**{tr('Choose how to enter data')}**")
    mode = st.radio("Entry mode", ["Manual entry", "Try demo data"], horizontal=True,
                    format_func=tr, label_visibility="collapsed", key="entry_mode")
    st.session_state.mode = mode

    demo_sets = {
        "Blood Disorders": {"Hemoglobin":9.5,"MCV":70.0,"MCH":22.0,"Ferritin":8.0,"Serum Iron":30.0,"TIBC":420.0,"WBC":7500.0,"Platelets":300000.0},
        "Diabetes": {"Fasting Glucose":145.0,"HbA1c":7.2,"Random Glucose":180.0},
        "Kidney Disorders": {"Creatinine":1.8,"BUN":25.0,"eGFR":55.0},
        "Thyroid Disorders": {"TSH":8.5,"Free T4":0.6,"Free T3":1.8},
    }
    demos = demo_sets.get(specialty, {})
    if mode == "Try demo data":
        st.info(tr("Demo data loaded"))
        patient_default = {"Blood Disorders":"Ahmed Mohamed","Diabetes":"Mohamed Ali","Kidney Disorders":"Omar Hassan","Thyroid Disorders":"Sara Ahmed"}.get(specialty,"Demo Patient")
        age_default = {"Blood Disorders":22,"Diabetes":45,"Kidney Disorders":50,"Thyroid Disorders":30}.get(specialty,30)
    else:
        patient_default = ""
        age_default = 25

    with st.form("patient_form", clear_on_submit=False):
        st.subheader(tr("Patient information"))
        c1,c2,c3 = st.columns([2,1,1])
        name = c1.text_input(tr("Patient name"), value=patient_default)
        age = c2.number_input(tr("Age"), min_value=0, max_value=120, value=age_default)
        sex = c3.selectbox(tr("Sex"), ["Male","Female","Other / not specified"], format_func=tr)
        symptoms_options = ["Fatigue","Dizziness","Increased thirst","Frequent urination","Swelling","Weight changes","Headache","Weakness","Palpitations"]
        symptoms = st.multiselect(tr("Symptoms"), symptoms_options, format_func=tr,
            default=(["Fatigue","Dizziness","Weakness"] if mode == "Try demo data" and specialty == "Blood Disorders" else
                     ["Increased thirst","Frequent urination"] if mode == "Try demo data" and specialty == "Diabetes" else
                     ["Swelling","Fatigue"] if mode == "Try demo data" and specialty == "Kidney Disorders" else
                     ["Fatigue","Weight changes"] if mode == "Try demo data" and specialty == "Thyroid Disorders" else []))
        st.subheader(tr("Laboratory results"))
        values = {}
        columns = st.columns(2)
        for i,(test,(low,high,unit)) in enumerate(LAB_RULES[specialty].items()):
            default = demos.get(test) if mode == "Try demo data" else None
            with columns[i % 2]:
                values[test] = st.number_input(f"{test} ({unit})", min_value=0.0, value=default, step=0.1, key=f"v_{specialty}_{mode}_{test}")
        submitted = st.form_submit_button(tr("Analyze results"), use_container_width=True)

    if submitted:
        if not name.strip():
            st.error("Please enter the patient name / من فضلك أدخل اسم المريض")
        elif not any(v is not None for v in values.values()):
            st.error("Enter at least one lab result / أدخل نتيجة تحليل واحدة على الأقل")
        else:
            st.session_state.report = {
                "name":name.strip(),"age":age,"sex":sex,"specialty":specialty,
                "symptoms":symptoms,"values":values,
                "analysis":analyze_lab_values(specialty,values,symptoms)
            }
            st.session_state.page = "results"
            st.rerun()

else:
    report = st.session_state.report
    if not report:
        st.warning("No analysis report yet. Please enter patient data first.")
        if st.button(tr("Back to data")):
            st.session_state.page = "input"; st.rerun()
    else:
        a = report["analysis"]
        st.markdown(f'<div class="hero"><div class="eyebrow" style="color:#caff35">MEDINOVA / REPORT</div><h2>{tr("Results")}</h2><p>{report["name"]}　•　{report["age"]} years　•　{tr(report["specialty"])}</p></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="result-dark"><div class="small">{tr("Possible pattern")}</div><div class="pattern">{a["possible_pattern"]}</div><div style="color:#a8abb2;margin-top:10px">Educational pattern matching — not a confirmed diagnosis.</div></div>', unsafe_allow_html=True)
        m1,m2,m3 = st.columns(3)
        m1.metric("Patient",report["name"])
        m2.metric("Age",report["age"])
        m3.metric("Out-of-range values",len(a["flagged_findings"]))
        st.subheader(tr("Entered values"))
        rows = [{"Test":x["test"],"Value":x["value"],"Unit":x["unit"],"Status":x["status"]} for x in a["findings"]]
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
        st.subheader(tr("Recommendations"))
        for rec in a["recommendations"]:
            st.write("• " + rec)
        st.warning("This is an educational demo, not a medical diagnosis. Lab reference ranges vary by laboratory and patient context. Consult a qualified healthcare professional.")
        left,right = st.columns(2)
        with left:
            if st.button(tr("Back to data"),use_container_width=True):
                st.session_state.page = "input"; st.rerun()
        with right:
            if st.button(tr("Start new analysis"),use_container_width=True):
                st.session_state.report = None
                st.session_state.page = "input"
                st.rerun()
