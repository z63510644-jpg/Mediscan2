from pathlib import Path
import streamlit as st
from analysis import analyze_lab_values
from medical_rules import LAB_RULES
from ml_model import predict_ckd

st.set_page_config(page_title="MediScan2", page_icon="✚", layout="wide", initial_sidebar_state="collapsed")

# Local CSS only: no remote fonts/assets, keeping initial load light.
st.markdown("""
<style>
:root {--bg:#f4f7fb;--card:#ffffff;--ink:#17243a;--muted:#66758a;--line:#e3eaf2;--teal:#167c80;--blue:#3568d4;--lime:#d9f36a;}
.stApp{background:var(--bg);color:var(--ink)}
.block-container{max-width:1120px;padding:1.15rem 1rem 2.5rem}
header[data-testid="stHeader"]{background:transparent}
h1,h2,h3{color:var(--ink)!important;font-weight:800!important}
.brand{background:linear-gradient(115deg,#fff,#edf5f8);border:1px solid var(--line);border-radius:22px;padding:18px 22px;margin-bottom:16px;display:flex;align-items:center;justify-content:space-between;box-shadow:0 7px 22px #243b5310}
.brand-name{font-size:1.45rem;font-weight:850;color:#17243a;letter-spacing:-.04em}
.brand-sub{font-size:.72rem;color:#738197;letter-spacing:.12em;font-weight:700}
.brand-icon{display:inline-flex;background:#d9f36a;color:#1b2b36;border-radius:12px;padding:8px 11px;margin-right:9px}
.hero{background:linear-gradient(120deg,#e6f3f4,#edf2ff);border:1px solid #dce9ed;border-radius:22px;padding:22px 24px;margin:10px 0 18px}
.eyebrow{color:#167c80;font-size:.72rem;letter-spacing:.12em;font-weight:850}
.hero h2{margin:.3rem 0;color:#17243a!important}
.hero p{color:#63758a;margin:0}
.step{padding:11px 14px;border-radius:13px;background:#e8edf4;color:#66758a;font-weight:750;text-align:center;margin-bottom:16px}
.step.active{background:#17243a;color:#d9f36a}
.step.done{background:#e3f2d0;color:#31511a}
div[data-testid="stForm"]{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:18px}
div[data-testid="stVerticalBlockBorderWrapper"]{background:white;border:1px solid var(--line);border-radius:18px}
.stTextInput input,.stNumberInput input,.stSelectbox div[data-baseweb="select"],.stMultiSelect div[data-baseweb="select"]{border-radius:12px!important}
.stButton>button,.stFormSubmitButton>button{border:0!important;border-radius:13px!important;min-height:45px;font-weight:800!important;background:#d9f36a!important;color:#203044!important;box-shadow:0 4px 12px #a9c64b25;transition:background .15s ease}
.stButton>button:hover,.stFormSubmitButton>button:hover{background:#c8e85a!important}
.stRadio [role="radiogroup"]{gap:8px;flex-wrap:wrap}
.stRadio [role="radio"]{background:#fff;border:1px solid var(--line);border-radius:12px;padding:9px 14px}
.stRadio [role="radio"][aria-checked="true"]{background:#e5f2f1;border:1px solid #78b9b8;color:#125d60}
div[data-testid="stAlert"]{border-radius:15px}
.result-card{background:#fff;border:1px solid var(--line);border-radius:20px;padding:20px 22px;margin:8px 0 15px;box-shadow:0 5px 18px #243b5309}
.result-label{font-size:.76rem;color:#6b7a90;font-weight:800;letter-spacing:.07em}
.disease{font-size:1.35rem;font-weight:850;color:#17243a;margin:.4rem 0}
.status{display:inline-block;border-radius:30px;padding:6px 12px;background:#e7f2e9;color:#28613a;font-weight:800;font-size:.83rem}
.status.warn{background:#fff1d8;color:#88580b}
.status.neutral{background:#e9eef6;color:#43546d}
div[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:14px;overflow:hidden}
@media(max-width:700px){.block-container{padding:.8rem .65rem 2rem}.brand{padding:14px 16px}.hero{padding:18px}.disease{font-size:1.12rem}}
</style>
""", unsafe_allow_html=True)

AR = {
"Blood Disorders":"أمراض الدم","Diabetes":"السكري","Kidney Disorders":"أمراض الكلى","Thyroid Disorders":"الغدة الدرقية",
"Patient information":"بيانات المريض","Patient name":"اسم المريض","Age":"العمر","Sex":"النوع","Male":"ذكر","Female":"أنثى","Other / not specified":"آخر / غير محدد",
"Symptoms":"الأعراض","Fatigue":"إرهاق","Dizziness":"دوخة","Increased thirst":"عطش زائد","Frequent urination":"كثرة التبول","Swelling":"تورم","Weight changes":"تغير الوزن","Headache":"صداع","Weakness":"ضعف","Palpitations":"خفقان",
"Manual entry":"إدخال يدوي","Try demo data":"تجربة بيانات تجريبية","Choose specialty":"اختر التخصص","Choose entry method":"اختر طريقة إدخال البيانات","Laboratory results":"نتائج التحاليل","Analyze results":"تحليل النتائج",
"Input data":"إدخال البيانات","Results":"النتائج","Analysis report":"تقرير التحليل","Back to data":"رجوع للبيانات","New analysis":"تحليل جديد","Entered values":"القيم المدخلة","Recommendations":"التوصيات","Disease type":"نوع المرض المحتمل",
"Possible iron-deficiency anemia":"احتمال نمط أنيميا نقص الحديد","Low hemoglobin (cause undetermined)":"انخفاض الهيموجلوبين (السبب غير محدد)","No anemia pattern detected in entered values":"لم تظهر مؤشرات أنيميا في القيم المدخلة",
"Diabetes-range screening result":"نتائج ضمن نطاق فحص السكري","Prediabetes-range result":"نتائج ضمن نطاق ما قبل السكري","No diabetes-range result detected":"لم تظهر مؤشرات ضمن نطاق السكري",
"Abnormal kidney-function screening values":"قيم وظائف الكلى غير طبيعية وتحتاج مراجعة","No kidney-function flag detected":"لم تظهر مؤشرات غير طبيعية لوظائف الكلى",
"Possible hypothyroid pattern":"احتمال نمط قصور الغدة الدرقية","Possible hyperthyroid pattern":"احتمال نمط فرط نشاط الغدة الدرقية","No clear thyroid pattern detected":"لم يظهر نمط واضح لاضطراب الغدة الدرقية",
"Insufficient data":"البيانات غير كافية","Not enough data":"بيانات غير كافية",
"Results show a pattern that can be consistent with iron-deficiency anemia.":"النتائج تُظهر نمطًا قد يتوافق مع أنيميا نقص الحديد.",
"Hemoglobin is below the demo interval; more tests and clinical assessment are needed.":"الهيموجلوبين أقل من النطاق التجريبي؛ يلزم استكمال الفحوصات والتقييم الطبي.",
"The entered hemoglobin, ferritin and MCV do not show the demo pattern for iron-deficiency anemia.":"القيم المدخلة لا تُظهر نمط أنيميا نقص الحديد وفق القواعد التجريبية.",
"One or more values meet a diabetes screening threshold; repeat/confirm testing and clinician review are required.":"قيمة أو أكثر وصلت لحدود فحص السكري؛ يلزم تأكيد التحليل ومراجعة الطبيب.",
"Values fall in a higher-risk (prediabetes) screening range, not a confirmed diabetes diagnosis.":"القيم ضمن نطاق زيادة خطر السكري (ما قبل السكري)، وليست تشخيصًا مؤكدًا.",
"The entered glucose screening value(s) do not meet the demo thresholds for diabetes or prediabetes.":"قيم السكر المدخلة لا تصل إلى الحدود التجريبية للسكري أو ما قبل السكري.",
"At least one kidney-related value is outside the demo interval; a single test cannot diagnose chronic kidney disease.":"هناك قيمة غير طبيعية لوظائف الكلى؛ تحليل واحد لا يكفي لتشخيص مرض كلوي مزمن.",
"The entered kidney-related value(s) do not show the demo abnormal pattern.":"القيم المدخلة لا تُظهر النمط غير الطبيعي وفق القواعد التجريبية.",
"TSH and Free T4 show a pattern that may be associated with an underactive thyroid; clinical confirmation is needed.":"النتائج قد تتوافق مع قصور الغدة الدرقية، وتحتاج تأكيدًا طبيًا.",
"TSH and Free T4 show a pattern that may be associated with an overactive thyroid; clinical confirmation is needed.":"النتائج قد تتوافق مع فرط نشاط الغدة الدرقية، وتحتاج تأكيدًا طبيًا.",
"The entered TSH and Free T4 do not show the demo patterns for hypo- or hyperthyroidism.":"القيم لا تُظهر نمطًا تجريبيًا واضحًا لقصور أو فرط نشاط الغدة.",
"needs_confirmation":"توجد مؤشرات وتحتاج تأكيدًا طبيًا","abnormal_finding":"نتيجة غير طبيعية تحتاج مراجعة","risk_range":"مؤشرات زيادة خطر","no_pattern":"لم تظهر مؤشرات وفق البيانات المدخلة","inconclusive":"غير حاسم — البيانات غير كافية",
}
EN_STATUS = {
"needs_confirmation":"Positive screening indicators — confirmation needed",
"abnormal_finding":"Abnormal finding — review needed",
"risk_range":"Increased risk range",
"no_pattern":"No indicators found in entered data",
"inconclusive":"Inconclusive — insufficient data",
}
def tr(text):
    if st.session_state.get("lang","العربية") == "العربية":
        return AR.get(text,text)
    return EN_STATUS.get(text,text)

if "page" not in st.session_state: st.session_state.page="input"
if "report" not in st.session_state: st.session_state.report=None
if "lang" not in st.session_state: st.session_state.lang="العربية"
if "mode" not in st.session_state: st.session_state.mode="Manual entry"
if "specialty" not in st.session_state: st.session_state.specialty=list(LAB_RULES)[0]

st.markdown('<div class="brand"><div><span class="brand-icon">✚</span><span class="brand-name">MediScan2</span><div class="brand-sub">EDUCATIONAL MEDICAL ML</div></div><div style="color:#167c80;font-weight:800">HEALTH DASHBOARD</div></div>',unsafe_allow_html=True)

# Compact, clear language switch (no external widget/dependency).
l1,l2=st.columns([1,4])
with l1:
    st.radio("Language / اللغة",["العربية","English"],horizontal=True,key="lang",label_visibility="collapsed")

s1,s2=st.columns(2)
with s1: st.markdown(f'<div class="step {"active" if st.session_state.page=="input" else "done"}">01　{tr("Input data")}</div>',unsafe_allow_html=True)
with s2: st.markdown(f'<div class="step {"active" if st.session_state.page=="results" else ""}">02　{tr("Analysis report")}</div>',unsafe_allow_html=True)

if st.session_state.page=="input":
    st.markdown(f'<div class="hero"><div class="eyebrow">MEDINOVA / HEALTH ANALYTICS</div><h2>{tr("Patient information")}</h2><p>{ "أدخل بيانات المريض أو جرّب بيانات تجريبية." if st.session_state.lang=="العربية" else "Enter patient information or try sample data."}</p></div>',unsafe_allow_html=True)
    st.markdown(f"**{tr('Choose specialty')}**")
    specialties=list(LAB_RULES)
    specialty=st.radio("Specialty",specialties,index=specialties.index(st.session_state.specialty),horizontal=True,format_func=tr,label_visibility="collapsed",key="specialty_choice")
    st.session_state.specialty=specialty

    st.markdown(f"**{tr('Choose entry method')}**")
    mode=st.radio("Entry method",["Manual entry","Try demo data"],horizontal=True,format_func=tr,label_visibility="collapsed",key="entry_mode")
    st.session_state.mode=mode

    demo_sets={
    "Blood Disorders":{"Hemoglobin":9.5,"MCV":70.0,"MCH":22.0,"Ferritin":8.0,"Serum Iron":30.0,"TIBC":420.0,"WBC":7500.0,"Platelets":300000.0},
    "Diabetes":{"Fasting Glucose":145.0,"HbA1c":7.2,"Random Glucose":180.0},
    "Kidney Disorders":{"Creatinine":1.8,"BUN":25.0,"eGFR":55.0},
    "Thyroid Disorders":{"TSH":8.5,"Free T4":0.6,"Free T3":1.8}}
    sample=demo_sets.get(specialty,{})
    sample_names={"Blood Disorders":"Ahmed Mohamed","Diabetes":"Mohamed Ali","Kidney Disorders":"Omar Hassan","Thyroid Disorders":"Sara Ahmed"}
    sample_ages={"Blood Disorders":22,"Diabetes":45,"Kidney Disorders":50,"Thyroid Disorders":30}
    default_name=sample_names.get(specialty,"Demo Patient") if mode=="Try demo data" else ""
    default_age=sample_ages.get(specialty,30) if mode=="Try demo data" else 25
    if mode=="Try demo data":
        st.info("بيانات افتراضية للاختبار فقط — يمكنك تعديلها." if st.session_state.lang=="العربية" else "Sample values for testing only — you can edit them.")

    with st.form("patient_form",clear_on_submit=False):
        st.subheader(tr("Patient information"))
        c1,c2,c3=st.columns([2,1,1])
        name=c1.text_input(tr("Patient name"),value=default_name)
        age=c2.number_input(tr("Age"),min_value=0,max_value=120,value=default_age)
        sex=c3.selectbox(tr("Sex"),["Male","Female","Other / not specified"],format_func=tr)
        symptoms_options=["Fatigue","Dizziness","Increased thirst","Frequent urination","Swelling","Weight changes","Headache","Weakness","Palpitations"]
        symptoms=c1.multiselect(tr("Symptoms"),symptoms_options,format_func=tr)
        st.subheader(tr("Laboratory results"))
        vals={}
        cols=st.columns(2)
        if specialty == "Kidney Disorders":
            st.caption("CKD model inputs — leave any unavailable result as Not provided.")
            vals["age"] = float(age)
            numeric_fields = [
                ("bp", "Blood pressure", "mmHg"),
                ("bgr", "Random blood glucose", "mg/dL"), ("bu", "Blood urea", "mg/dL"),
                ("sc", "Serum creatinine", "mg/dL"), ("sod", "Sodium", "mEq/L"),
                ("pot", "Potassium", "mEq/L"), ("hemo", "Hemoglobin", "g/dL"),
                ("pcv", "Packed cell volume", "%"), ("wc", "White blood cell count", "cells/cumm"),
                ("rc", "Red blood cell count", "million/cmm"),
            ]
            for i, (key, label, unit) in enumerate(numeric_fields):
                with cols[i % 2]:
                    suffix = f" ({unit})" if unit else ""
                    vals[key] = st.number_input(f"{label}{suffix}", min_value=0.0, value=None, step=0.1, key=f"ckd_{key}")
            categorical_fields = [
                ("sg", "Specific gravity", ["1.005", "1.010", "1.015", "1.020", "1.025"]),
                ("al", "Urine albumin", ["0", "1", "2", "3", "4", "5"]),
                ("su", "Urine sugar", ["0", "1", "2", "3", "4", "5"]),
                ("rbc", "Red blood cells", ["normal", "abnormal"]),
                ("pc", "Pus cells", ["normal", "abnormal"]),
                ("pcc", "Pus cell clumps", ["present", "notpresent"]),
                ("ba", "Bacteria", ["present", "notpresent"]),
                ("htn", "Hypertension", ["yes", "no"]),
                ("dm", "Diabetes mellitus", ["yes", "no"]),
                ("cad", "Coronary artery disease", ["yes", "no"]),
                ("appet", "Appetite", ["good", "poor"]),
                ("pe", "Pedal edema", ["yes", "no"]),
                ("ane", "Anemia", ["yes", "no"]),
            ]
            cat_cols = st.columns(2)
            for i, (key, label, choices) in enumerate(categorical_fields):
                with cat_cols[i % 2]:
                    selected = st.selectbox(label, ["Not provided"] + choices, key=f"ckd_cat_{key}")
                    vals[key] = None if selected == "Not provided" else selected
        else:
            for i,(test,(low,high,unit)) in enumerate(LAB_RULES[specialty].items()):
                with cols[i%2]:
                    vals[test]=st.number_input(f"{test} ({unit})",min_value=0.0,value=float(sample[test]) if mode=="Try demo data" and test in sample else None,step=0.1,key=f"lab_{specialty}_{mode}_{test}")
        submit=st.form_submit_button(tr("Analyze results"),use_container_width=True)
    if submit:
        if not name.strip():
            st.error("من فضلك أدخل اسم المريض." if st.session_state.lang=="العربية" else "Please enter the patient name.")
        elif not any(v is not None for k, v in vals.items() if k != "age"):
            st.error("أدخل نتيجة تحليل واحدة على الأقل." if st.session_state.lang=="العربية" else "Enter at least one laboratory result.")
        else:
            if specialty == "Kidney Disorders":
                try:
                    ml_result = predict_ckd(vals)
                    st.session_state.report={"name":name.strip(),"age":age,"sex":sex,"specialty":specialty,"symptoms":symptoms,"values":vals,"ml_prediction":ml_result}
                except FileNotFoundError as exc:
                    st.error(str(exc))
                    st.stop()
            else:
                st.session_state.report={"name":name.strip(),"age":age,"sex":sex,"specialty":specialty,"symptoms":symptoms,"values":vals,"analysis":analyze_lab_values(specialty,vals,symptoms)}
            st.session_state.page="results"
            st.rerun()

else:
    report=st.session_state.report
    if not report:
        st.warning("لا توجد نتائج بعد." if st.session_state.lang=="العربية" else "No report yet.")
        if st.button(tr("Back to data")): st.session_state.page="input";st.rerun()
    else:
        st.markdown(f'<div class="hero"><div class="eyebrow">MEDINOVA / REPORT</div><h2>{tr("Results")}</h2><p>{report["name"]}　•　{tr(report["specialty"])}　•　{report["age"]}</p></div>',unsafe_allow_html=True)
        if report.get("ml_prediction"):
            prediction = report["ml_prediction"]
            positive = prediction["prediction"] == 1
            st.markdown('<div class="result-card">', unsafe_allow_html=True)
            st.markdown("**Machine Learning output**")
            st.markdown("**Model prediction: CKD class**" if positive else "**Model prediction: Not-CKD class**")
            st.metric("Model-estimated CKD probability", f"{prediction['probability']:.1%}")
            st.caption(f"Selected model: {prediction['model_name']}")
            if prediction.get("cv_auc") is not None and prediction.get("cv_recall") is not None:
                st.caption(f"Training CV ROC-AUC: {prediction['cv_auc']:.3f} | Training CV Recall: {prediction['cv_recall']:.3f}")
            if prediction.get("dataset_rows") is not None and prediction.get("test_rows") is not None:
                st.caption(f"Dataset: {prediction['dataset_rows']} rows | Hold-out test: {prediction['test_rows']} rows")
            importance_rows = prediction.get("feature_importance", [])
            if importance_rows:
                st.subheader("Top model features (educational explanation)")
                st.dataframe(importance_rows[:10], use_container_width=True, hide_index=True)
                importance_plot = Path("results/feature_importance.png")
                if importance_plot.exists():
                    st.image(str(importance_plot), caption="Feature importance from the selected model")
            st.markdown('</div>', unsafe_allow_html=True)
            st.warning("تنبيه: هذه نتيجة نموذج تعليمي مبني على Dataset بحثية صغيرة، وليست تشخيصًا طبيًا أو بديلًا عن الطبيب. الاحتمال المعروض ليس احتمالًا سريريًا معايرًا.")
            st.subheader("Entered CKD features")
            st.json(report["values"])
            st.info("Model output is for coursework and demonstration only. Do not use it to make healthcare decisions.")
            b1,b2=st.columns(2)
            with b1:
                if st.button(tr("Back to data"),use_container_width=True): st.session_state.page="input";st.rerun()
            with b2:
                if st.button(tr("New analysis"),use_container_width=True):
                    st.session_state.report=None;st.session_state.page="input";st.rerun()
        else:
            a=report["analysis"]
            status=a["screening_status"]
            status_label=tr(status)
            css="warn" if status in ("needs_confirmation","abnormal_finding","risk_range") else "neutral" if status=="inconclusive" else ""
            st.markdown(f'<div class="result-card"><div class="result-label">{tr("Disease type")}</div><div class="disease">{tr(a["disease_type"])}</div><span class="status {css}">{status_label}</span><p style="margin:13px 0 0;color:#53647a">{tr(a["possible_pattern"])}</p></div>',unsafe_allow_html=True)
            if st.session_state.lang=="العربية":
                st.warning("تنبيه: النتيجة فحص مبدئي تعليمي وليست حكمًا بأن المريض مصاب أو غير مصاب. تأكيد المرض يحتاج طبيبًا وفحوصات مناسبة.")
            else:
                st.warning("Important: this is an educational screening result, not a definitive yes/no diagnosis. A clinician and appropriate confirmatory tests are needed.")
            st.subheader(tr("Entered values"))
            rows=[{"Test":x["test"],"Value":x["value"],"Unit":x["unit"],"Status":x["status"]} for x in a["findings"]]
            st.dataframe(rows,use_container_width=True,hide_index=True)
            st.subheader(tr("Recommendations"))
            for rec in a["recommendations"]:
                st.write("• "+rec)
            b1,b2=st.columns(2)
            with b1:
                if st.button(tr("Back to data"),use_container_width=True): st.session_state.page="input";st.rerun()
            with b2:
                if st.button(tr("New analysis"),use_container_width=True):
                    st.session_state.report=None;st.session_state.page="input";st.rerun()
