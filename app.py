import streamlit as st
from analysis import analyze_lab_values
from medical_rules import LAB_RULES, SPECIALTY_LABELS

st.set_page_config(page_title="MediNova", page_icon="🩺", layout="wide")
st.markdown("""
<style>
.stApp {background:#f5f8f6}
.block-container {max-width:1150px;padding-top:2rem}
h1,h2,h3 {color:#153d36}
div[data-testid="stMetric"] {background:white;padding:14px;border-radius:14px}
</style>
""", unsafe_allow_html=True)

AR = {
    "Blood Disorders":"أمراض الدم", "Diabetes":"السكري",
    "Kidney Disorders":"أمراض الكلى", "Thyroid Disorders":"الغدة الدرقية",
    "Patient data":"بيانات المريض", "Patient name":"اسم المريض",
    "Age":"العمر", "Sex":"النوع", "Male":"ذكر", "Female":"أنثى",
    "Other / not specified":"آخر / غير محدد", "Symptoms":"الأعراض",
    "Fatigue":"إرهاق", "Dizziness":"دوخة", "Increased thirst":"عطش زائد",
    "Frequent urination":"كثرة التبول", "Swelling":"تورم", "Weight changes":"تغير الوزن",
    "Headache":"صداع", "Weakness":"ضعف", "Palpitations":"خفقان",
    "Laboratory results":"نتائج التحاليل", "Run analysis":"تحليل البيانات",
    "Results":"النتائج", "Possible pattern":"النمط المحتمل",
    "Entered values":"القيم المدخلة", "Recommendations":"التوصيات",
}
def t(s):
    return AR.get(s, s) if st.session_state.get("lang") == "العربية" else s

st.title("🩺 MediNova")
st.caption("Medical Data Insights • Educational demonstration")
st.selectbox("Language / اللغة", ["English", "العربية"], key="lang")
st.header(t("Patient data"))
with st.form("analysis_form"):
    c1,c2,c3 = st.columns(3)
    name = c1.text_input(t("Patient name"))
    age = c2.number_input(t("Age"), min_value=0, max_value=120, value=25)
    sex = c3.selectbox(t("Sex"), ["Male","Female","Other / not specified"], format_func=t)
    specialty = st.selectbox("Specialty / التخصص", list(LAB_RULES), format_func=t)
    symptoms_options = ["Fatigue","Dizziness","Increased thirst","Frequent urination","Swelling","Weight changes","Headache","Weakness","Palpitations"]
    symptoms = st.multiselect(t("Symptoms"), symptoms_options, format_func=t)
    st.subheader(t("Laboratory results"))
    values = {}
    cols = st.columns(2)
    for i, (test, (low, high, unit)) in enumerate(LAB_RULES[specialty].items()):
        with cols[i % 2]:
            values[test] = st.number_input(f"{test} ({unit})", min_value=0.0, value=None, step=0.1, key=f"lab_{specialty}_{test}")
    submitted = st.form_submit_button(t("Run analysis"), use_container_width=True)

if submitted:
    if not name.strip():
        st.error("Please enter the patient name / من فضلك أدخل اسم المريض")
    elif not any(v is not None for v in values.values()):
        st.error("Enter at least one laboratory result / أدخل نتيجة تحليل واحدة على الأقل")
    else:
        st.session_state["report"] = {
            "name": name, "age": age, "sex": sex, "specialty": specialty,
            "symptoms": symptoms, "values": values,
            "analysis": analyze_lab_values(specialty, values, symptoms)
        }

report = st.session_state.get("report")
if report:
    st.divider()
    st.header(t("Results"))
    a = report["analysis"]
    st.write(f"**{t('Patient name')}:** {report['name']}  |  **{t('Age')}:** {report['age']}  |  **{t('Specialty')}:** {t(report['specialty'])}")
    st.subheader(t("Possible pattern"))
    st.info(a["possible_pattern"])
    st.warning("This is an educational pattern-matching result, NOT a medical diagnosis. Lab ranges vary by lab and patient. Please consult a qualified clinician.")
    st.subheader(t("Entered values"))
    rows = [{"Test": k, "Value": v, "Unit": LAB_RULES[report["specialty"]][k][2]} for k,v in report["values"].items() if v is not None]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    st.subheader(t("Recommendations"))
    for rec in a["recommendations"]:
        st.write("• " + rec)
    if st.button("Start a new analysis / تحليل جديد"):
        st.session_state.pop("report", None)
        st.rerun()
