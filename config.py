"""
MediNova - Project Configuration
Educational demo only; not for real medical diagnosis.
"""

APP_NAME = "MediNova"
APP_TAGLINE = "Medical Analysis & Insights"
APP_VERSION = "1.0.0"
DEMO_MODE = True

# Streamlit layout
LAYOUT = "wide"
SIDEBAR_STATE = "expanded"

# Visual identity
COLORS = {
    "primary": "#347E70",
    "primary_dark": "#286458",
    "background": "#F7F9F8",
    "surface": "#FFFFFF",
    "text": "#233C34",
    "muted": "#82918A",
    "border": "#E7ECE9",
    "success": "#3C8D70",
    "warning": "#D49A35",
    "danger": "#C95C5C",
}

# Main navigation - keep the app to three pages
PAGES = {
    "dashboard": "Dashboard",
    "new_analysis": "New Analysis",
    "results": "Results & Reports",
}

# Demo specialties
SPECIALTIES = {
    "blood": "Blood Disorders",
    "diabetes": "Diabetes & Endocrine",
    "kidney": "Kidney Disorders",
    "liver": "Liver Disorders",
    "thyroid": "Thyroid Disorders",
    "nutrition": "Vitamins & Nutrition",
}

GENDER_OPTIONS = ["Male", "Female", "Other / Prefer not to say"]

# Simple symptom options for the demo interface
COMMON_SYMPTOMS = [
    "Fatigue",
    "Headache",
    "Dizziness",
    "Nausea",
    "Increased thirst",
    "Frequent urination",
    "Abdominal pain",
    "Shortness of breath",
    "Unintentional weight change",
    "None of these",
]

MEDICAL_DISCLAIMER = (
    "MediNova is an educational demonstration. It does not provide a diagnosis, "
    "and its outputs must not be used to make medical decisions. Consult a qualified "
    "healthcare professional for medical advice."
)
