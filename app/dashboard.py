import streamlit as st
import pandas as pd
import numpy as np
import joblib
import os
import plotly.express as px
import plotly.graph_objects as go

# Konfigurasi Page
st.set_page_config(page_title="GKB Attendance Risk Dashboard", layout="wide", initial_sidebar_state="expanded")

# Load CSS
def local_css(file_name):
    with open(file_name) as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

local_css(os.path.join("app", "style.css"))

# Path resources
DASHBOARD_DATA_PATH = os.path.join("outputs", "dashboard", "dashboard_data.csv")
SHAP_RF_PATH = os.path.join("outputs", "dashboard", "shap_values_rf.pkl")
SHAP_XGB_PATH = os.path.join("outputs", "dashboard", "shap_values_xgb.pkl")
FEATURE_NAMES_PATH = os.path.join("outputs", "dashboard", "feature_names.pkl")

# Konstanta Model
RF_THRESHOLD = 0.45
XGB_THRESHOLD = 0.55

# Helper UI functions
def render_risk_badge(status):
    if status == 'Berisiko':
        return f'<span class="badge-risk">{status}</span>'
    return f'<span class="badge-safe">{status}</span>'

def render_feature_card(title, value):
    return f"""
    <div class="custom-card" style="padding: 1rem;">
        <div class="custom-card-title">{title}</div>
        <div class="custom-card-value">{value}</div>
    </div>
    """

@st.cache_data
def load_data():
    if not os.path.exists(DASHBOARD_DATA_PATH):
        return pd.DataFrame()
    df = pd.read_csv(DASHBOARD_DATA_PATH)
    # Fix bug: handle mixed types in Wilayah by normalizing to string
    df['Wilayah_Display'] = df['Wilayah'].fillna('Unknown').astype(str)
    
    df['RF_Risk_Label'] = df['RF_Prob'].apply(lambda x: "Berisiko" if x >= RF_THRESHOLD else "Aman")
    df['XGB_Risk_Label'] = df['XGB_Prob'].apply(lambda x: "Berisiko" if x >= XGB_THRESHOLD else "Aman")
    df['Nomor_str'] = df['Nomor'].astype(str)
    return df

@st.cache_resource
def load_shap():
    if not os.path.exists(SHAP_XGB_PATH):
        return None, None, None
    shap_vals_rf = joblib.load(SHAP_RF_PATH)
    shap_vals_xgb = joblib.load(SHAP_XGB_PATH)
    feature_names = joblib.load(FEATURE_NAMES_PATH)
    return shap_vals_rf, shap_vals_xgb, feature_names

df = load_data()
if df.empty:
    st.error("Data dashboard belum tersedia. Harap jalankan pipeline modeling terlebih dahulu.")
    st.stop()

shap_rf, shap_xgb, feature_names = load_shap()

# Sidebar Navigation
st.sidebar.title("GKB Dashboard")
st.sidebar.markdown("---")
page = st.sidebar.radio("Navigasi Utama", [
    "1. Overview", 
    "2. Priority Jemaat", 
    "3. Detail Jemaat & SHAP", 
    "4. Model Information"
])
st.sidebar.markdown("---")

# Global filter settings (sidebar)
st.sidebar.subheader("Perspektif Global")
model_choice = st.sidebar.selectbox("Fokus Analisis (Untuk Overview & Priority)", ["Random Forest", "XGBoost"])

if model_choice == "Random Forest":
    prob_col = "RF_Prob"
    label_col = "RF_Risk_Label"
    shap_values = shap_rf
    current_threshold = RF_THRESHOLD
else:
    prob_col = "XGB_Prob"
    label_col = "XGB_Risk_Label"
    shap_values = shap_xgb
    current_threshold = XGB_THRESHOLD


if page == "1. Overview":
    st.markdown("<h1>Prediksi Risiko Penurunan Keaktifan Jemaat</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: var(--text-muted); font-size: 1.1rem; margin-bottom: 2rem;'>Prediksi menggunakan histori kehadiran sampai 31 Desember 2025.</p>", unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    total_jemaat = len(df)
    aman_count = len(df[df[label_col] == 'Aman'])
    berisiko_count = len(df[df[label_col] == 'Berisiko'])
    risk_percentage = (berisiko_count / total_jemaat * 100) if total_jemaat > 0 else 0

    col1.metric("Total Jemaat", total_jemaat)
    col2.metric("Aman", aman_count)
    col3.metric("Berisiko", berisiko_count)
    col4.metric("Persentase Risiko", f"{risk_percentage:.1f}%")
    
    st.markdown("<br><br>", unsafe_allow_html=True)
    
    # Plotly pie chart
    fig = px.pie(
        names=['Aman', 'Berisiko'], 
        values=[aman_count, berisiko_count], 
        color=['Aman', 'Berisiko'],
        color_discrete_map={'Aman': '#10B981', 'Berisiko': '#CD2179'},
        hole=0.4
    )
    fig.update_layout(
        title_text=f"Distribusi Risiko ({model_choice})", 
        title_font=dict(size=18, color='#7A3691', family="Inter"),
        margin=dict(t=50, b=20, l=20, r=20)
    )
    st.plotly_chart(fig, use_container_width=True)


elif page == "2. Priority Jemaat":
    st.markdown("<h1>Priority Jemaat</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: var(--text-muted); margin-bottom: 2rem;'>Daftar jemaat diurutkan berdasarkan probabilitas risiko dari tinggi ke rendah. Gunakan tabel ini untuk alokasi prioritas pastoral.</p>", unsafe_allow_html=True)
    
    # Filters
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        search_nomor = st.text_input("Search Nomor", placeholder="Ketik Nomor Jemaat...")
    with col_f2:
        wilayah_options = sorted(df['Wilayah_Display'].unique().tolist())
        wilayah_filter = st.multiselect("Filter Wilayah", wilayah_options, default=wilayah_options)
    with col_f3:
        risk_filter = st.multiselect("Filter Prediksi Risiko", ["Aman", "Berisiko"], default=["Aman", "Berisiko"])
        
    filtered_df = df[(df[label_col].isin(risk_filter)) & (df['Wilayah_Display'].isin(wilayah_filter))]
    if search_nomor:
        filtered_df = filtered_df[filtered_df['Nomor_str'].str.contains(search_nomor)]
        
    priority_cols = ['Nomor', 'Wilayah_Display', prob_col, label_col]
    df_display = filtered_df[priority_cols].sort_values(by=prob_col, ascending=False).copy()
    df_display = df_display.rename(columns={
        'Wilayah_Display': 'Wilayah',
        prob_col: "Probability Berisiko",
        label_col: "Prediksi Risiko"
    })
    
    # Styler for visual consistency
    styler = df_display.style.format({"Probability Berisiko": "{:.2%}"}) \
        .map(lambda x: 'color: #CD2179; font-weight: 600' if x == 'Berisiko' else 'color: #10B981; font-weight: 600', subset=['Prediksi Risiko'])
    
    st.dataframe(styler, use_container_width=True, hide_index=True)


elif page == "3. Detail Jemaat & SHAP":
    st.markdown("<h1>Detail Jemaat & Penjelasan Prediksi</h1>", unsafe_allow_html=True)
    
    member_list = df['Nomor'].tolist()
    if 'selected_nomor' not in st.session_state:
        st.session_state.selected_nomor = member_list[0]
        
    col_s1, col_s2 = st.columns([1, 2])
    with col_s1:
        selected_nomor = st.selectbox("Pilih Nomor Jemaat", member_list, index=member_list.index(st.session_state.selected_nomor))
        st.session_state.selected_nomor = selected_nomor
        
    jemaat_idx = df.index[df['Nomor'] == selected_nomor].tolist()[0]
    jemaat_data = df.iloc[jemaat_idx]
    
    st.markdown("<hr>", unsafe_allow_html=True)
    
    # Member Header
    st.markdown(f"### Profil Jemaat ID: {selected_nomor}")
    st.write(f"**Gender:** {jemaat_data['Gender']} &nbsp;&nbsp;|&nbsp;&nbsp; **Wilayah:** {jemaat_data['Wilayah_Display']}")
    
    st.markdown("<br>#### Historis Kehadiran (Hingga 31 Des 2025)", unsafe_allow_html=True)
    
    fc1, fc2, fc3, fc4, fc5 = st.columns(5)
    with fc1:
        st.markdown(render_feature_card("Hadir 2024", jemaat_data['Total_Hadir_2024']), unsafe_allow_html=True)
    with fc2:
        st.markdown(render_feature_card("Hadir 2025", jemaat_data['Total_Hadir_2025']), unsafe_allow_html=True)
    with fc3:
        st.markdown(render_feature_card("Active Mos '25", jemaat_data.get('Active_Months_2025', '?')), unsafe_allow_html=True)
    with fc4:
        st.markdown(render_feature_card("Variability '25", f"{jemaat_data.get('Variability_2025', 0):.2f}"), unsafe_allow_html=True)
    with fc5:
        st.markdown(render_feature_card("Trend H2-H1", jemaat_data.get('Trend_H2_H1_2025', '?')), unsafe_allow_html=True)
        
    st.markdown("<br>#### Hasil Klasifikasi Prediktif", unsafe_allow_html=True)
    mc1, mc2 = st.columns(2)
    with mc1:
        st.markdown(f"""
        <div class="custom-card">
            <h3 style="margin-top:0;">Random Forest</h3>
            <p style="font-size:1.5rem; font-weight:700; margin-bottom:0;">{jemaat_data['RF_Prob']:.2%}</p>
            <p style="color:var(--text-muted); font-size:0.9rem;">Probability Risiko (Threshold = {RF_THRESHOLD})</p>
            <div style="margin-top: 1rem;">{render_risk_badge(jemaat_data['RF_Risk_Label'])}</div>
        </div>
        """, unsafe_allow_html=True)
    with mc2:
        st.markdown(f"""
        <div class="custom-card">
            <h3 style="margin-top:0;">XGBoost</h3>
            <p style="font-size:1.5rem; font-weight:700; margin-bottom:0;">{jemaat_data['XGB_Prob']:.2%}</p>
            <p style="color:var(--text-muted); font-size:0.9rem;">Probability Risiko (Threshold = {XGB_THRESHOLD})</p>
            <div style="margin-top: 1rem;">{render_risk_badge(jemaat_data['XGB_Risk_Label'])}</div>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<br>#### Kontribusi Fitur terhadap Prediksi", unsafe_allow_html=True)
    st.info("Nilai SHAP menunjukkan kontribusi fitur terhadap output prediksi model, bukan hubungan sebab-akibat.")
    
    if shap_values is not None:
        if len(shap_values.shape) == 3:
            # Random Forest SHAP values shape: (N_samples, N_features, N_classes)
            contributions = shap_values[jemaat_idx, :, 1]
        else:
            # XGBoost SHAP values shape: (N_samples, N_features)
            contributions = shap_values[jemaat_idx]
            
        feat_df = pd.DataFrame({'Feature': feature_names, 'Contribution': contributions})
        feat_df = feat_df[feat_df['Contribution'] != 0].sort_values(by='Contribution', key=abs, ascending=True)
        
        feat_df['Color'] = np.where(feat_df['Contribution'] > 0, '#CD2179', '#7A3691')
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            y=feat_df['Feature'],
            x=feat_df['Contribution'],
            orientation='h',
            marker_color=feat_df['Color'],
            name='SHAP Value'
        ))
        
        fig.update_layout(
            title=f"SHAP Local Explanation ({model_choice})",
            title_font=dict(size=16, color='#7A3691', family="Inter"),
            xaxis_title="Kontribusi Fitur Terhadap Prediksi Risiko",
            yaxis_title="",
            margin=dict(l=20, r=20, t=50, b=20),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)'
        )
        
        fig.add_annotation(
            x=1, y=1.05, xref='paper', yref='paper', showarrow=False,
            text='<span style="color:#CD2179">■</span> Meningkatkan Risiko &nbsp;&nbsp;&nbsp; <span style="color:#7A3691">■</span> Menurunkan Risiko',
            font=dict(size=12)
        )
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("SHAP Values tidak ditemukan.")

elif page == "4. Model Information":
    st.markdown("<h1>Informasi Kandidat Model</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: var(--text-muted); margin-bottom: 2rem;'>Penelitian ini menggunakan dua kandidat model yang dievaluasi secara setara. Keputusan klasifikasi didasarkan pada threshold optimal yang diseleksi dari validasi Out-Of-Fold (OOF).</p>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"""
        <div class="custom-card">
            <h2>Random Forest</h2>
            <hr style="border:0; border-top:1px solid #E5E7EB; margin-bottom:1rem;">
            <table style="width:100%; text-align:left; line-height:2;">
                <tr><th style="background:transparent!important; color:var(--text-muted)!important; width:50%;">Status</th><td style="font-weight:600;">Kandidat Model</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">Threshold OOF</th><td style="font-weight:600;">{RF_THRESHOLD}</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">Accuracy</th><td>78.7%</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">F1 Score</th><td>0.591</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">Precision</th><td>48.3%</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">Recall</th><td>76.3%</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">ROC-AUC</th><td>0.844</td></tr>
            </table>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown(f"""
        <div class="custom-card">
            <h2>XGBoost</h2>
            <hr style="border:0; border-top:1px solid #E5E7EB; margin-bottom:1rem;">
            <table style="width:100%; text-align:left; line-height:2;">
                <tr><th style="background:transparent!important; color:var(--text-muted)!important; width:50%;">Status</th><td style="font-weight:600;">Kandidat Model</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">Threshold OOF</th><td style="font-weight:600;">{XGB_THRESHOLD}</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">Accuracy</th><td>80.3%</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">F1 Score</th><td>0.626</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">Precision</th><td>50.8%</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">Recall</th><td>81.5%</td></tr>
                <tr><th style="background:transparent!important; color:var(--text-muted)!important;">ROC-AUC</th><td>0.838</td></tr>
            </table>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("---")
    st.markdown("### Fitur Terkunci (Locked Predictors)")
    st.markdown("Tujuh (7) fitur yang digunakan dalam modeling berdasarkan audit pipeline final:")
    st.markdown("""
    1. Gender
    2. Wilayah
    3. Total_Hadir_2024
    4. Total_Hadir_2025
    5. Active_Months_2025
    6. Variability_2025
    7. Trend_H2_H1_2025
    """)
