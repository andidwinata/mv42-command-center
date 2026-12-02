import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from streamlit_gsheets import GSheetsConnection
from datetime import datetime
import io
import re

# ==============================================================================
# 1. KONFIGURASI HALAMAN & PEMETAAN DIVISI
# ==============================================================================
st.set_page_config(
    page_title="MV42 Sales Diagnostic & Command Center",
    page_icon="📊",
    layout="wide"
)

DIVISI_MAP = {
    "5": "COFFEE",
    "05": "COFFEE",
    "6": "CEREAL",
    "06": "CEREAL",
    "8": "INSTANT FOOD",
    "08": "INSTANT FOOD",
    "16": "HOMECARE"
}

DEFAULT_TARGETS_2026_12 = [
    {"bulan_tahun": "2026-12", "kode_sales": "706013", "nama_sales": "M2-TO IRHAM", "level_target": "ALL", "divisi": "ALL", "target_omset": 364558882},
    {"bulan_tahun": "2026-12", "kode_sales": "706015", "nama_sales": "M2-KMLK FAHRUL", "level_target": "ALL", "divisi": "ALL", "target_omset": 233607295},
    {"bulan_tahun": "2026-12", "kode_sales": "706029", "nama_sales": "M2- FARADILA KMT", "level_target": "ALL", "divisi": "ALL", "target_omset": 58080042},
    {"bulan_tahun": "2026-12", "kode_sales": "924503", "nama_sales": "M2- MUH. AMIN KVS ST", "level_target": "ALL", "divisi": "ALL", "target_omset": 58080042},
    {"bulan_tahun": "2026-12", "kode_sales": "924504", "nama_sales": "M2-TO AKLAM", "level_target": "ALL", "divisi": "ALL", "target_omset": 253917027},
    {"bulan_tahun": "2026-12", "kode_sales": "924518", "nama_sales": "M2- TO TAUFIK", "level_target": "ALL", "divisi": "ALL", "target_omset": 371822213},
    {"bulan_tahun": "2026-12", "kode_sales": "706013", "nama_sales": "M2-TO IRHAM", "level_target": "DIVISI", "divisi": "COFFEE", "target_omset": 61238320},
    {"bulan_tahun": "2026-12", "kode_sales": "706015", "nama_sales": "M2-KMLK FAHRUL", "level_target": "DIVISI", "divisi": "COFFEE", "target_omset": 49461720},
    {"bulan_tahun": "2026-12", "kode_sales": "924504", "nama_sales": "M2-TO AKLAM", "level_target": "DIVISI", "divisi": "COFFEE", "target_omset": 51817040},
    {"bulan_tahun": "2026-12", "kode_sales": "924518", "nama_sales": "M2- TO TAUFIK", "level_target": "DIVISI", "divisi": "COFFEE", "target_omset": 54172360},
    {"bulan_tahun": "2026-12", "kode_sales": "706013", "nama_sales": "M2-TO IRHAM", "level_target": "DIVISI", "divisi": "CEREAL", "target_omset": 160618097},
    {"bulan_tahun": "2026-12", "kode_sales": "706015", "nama_sales": "M2-KMLK FAHRUL", "level_target": "DIVISI", "divisi": "CEREAL", "target_omset": 101129913},
    {"bulan_tahun": "2026-12", "kode_sales": "924504", "nama_sales": "M2-TO AKLAM", "level_target": "DIVISI", "divisi": "CEREAL", "target_omset": 107078731},
    {"bulan_tahun": "2026-12", "kode_sales": "924518", "nama_sales": "M2- TO TAUFIK", "level_target": "DIVISI", "divisi": "CEREAL", "target_omset": 166566915},
    {"bulan_tahun": "2026-12", "kode_sales": "706013", "nama_sales": "M2-TO IRHAM", "level_target": "DIVISI", "divisi": "INSTANT FOOD", "target_omset": 50751680},
    {"bulan_tahun": "2026-12", "kode_sales": "706015", "nama_sales": "M2-KMLK FAHRUL", "level_target": "DIVISI", "divisi": "INSTANT FOOD", "target_omset": 27188400},
    {"bulan_tahun": "2026-12", "kode_sales": "924504", "nama_sales": "M2-TO AKLAM", "level_target": "DIVISI", "divisi": "INSTANT FOOD", "target_omset": 32626080},
    {"bulan_tahun": "2026-12", "kode_sales": "924518", "nama_sales": "M2- TO TAUFIK", "level_target": "DIVISI", "divisi": "INSTANT FOOD", "target_omset": 52564240},
    {"bulan_tahun": "2026-12", "kode_sales": "706013", "nama_sales": "M2-TO IRHAM", "level_target": "DIVISI", "divisi": "HOMECARE", "target_omset": 91950785},
    {"bulan_tahun": "2026-12", "kode_sales": "706015", "nama_sales": "M2-KMLK FAHRUL", "level_target": "DIVISI", "divisi": "HOMECARE", "target_omset": 55827262},
    {"bulan_tahun": "2026-12", "kode_sales": "924504", "nama_sales": "M2-TO AKLAM", "level_target": "DIVISI", "divisi": "HOMECARE", "target_omset": 62395175},
    {"bulan_tahun": "2026-12", "kode_sales": "924518", "nama_sales": "M2- TO TAUFIK", "level_target": "DIVISI", "divisi": "HOMECARE", "target_omset": 98518698},
]

# ==============================================================================
# 2. KONEKSI & FUNGSI GOOGLE SHEETS
# ==============================================================================
conn = st.connection("gsheets", type=GSheetsConnection)

@st.cache_data(ttl=300)
def load_sheet(worksheet_name):
    df = conn.read(worksheet=worksheet_name, ttl=0)
    return df.dropna(how="all")

def save_sheet(worksheet_name, df_data):
    conn.update(worksheet=worksheet_name, data=df_data)
    st.cache_data.clear()

def map_divisi(val):
    s = str(val).strip().replace(".0", "").upper()
    if s in DIVISI_MAP:
        return DIVISI_MAP[s]
    if s in ["COFFEE", "CEREAL", "INSTANT FOOD", "HOMECARE"]:
        return s
    return s

def normalize_periode(val):
    """Mengubah berbagai format kolom PERIODE (202612, 12-2026, 2026/12, Des-26) menjadi YYYY-MM."""
    s = str(val).strip().replace(".0", "")
    # Format YYYYMM (misal 202612)
    if re.fullmatch(r"20\d{2}(0[1-9]|1[0-2])", s):
        return f"{s[:4]}-{s[4:6]}"
    # Format MMYYYY (misal 122026)
    if re.fullmatch(r"(0[1-9]|1[0-2])20\d{2}", s):
        return f"{s[2:6]}-{s[:2]}"
    # Format YYYY-MM atau YYYY/MM
    m1 = re.match(r"^(20\d{2})[-/](0?[1-9]|1[0-2])", s)
    if m1:
        return f"{m1.group(1)}-{int(m1.group(2)):02d}"
    # Format DD/MM/YYYY atau MM/YYYY
    m2 = re.match(r"^(?:\d{1,2}[-/])?(0?[1-9]|1[0-2])[-/](20\d{2})$", s)
    if m2:
        return f"{m2.group(2)}-{int(m2.group(1)):02d}"
    # Fallback pandas to_datetime
    dt = pd.to_datetime(s, errors="coerce")
    if pd.notna(dt) and 2020 <= dt.year <= 2035:
        return dt.strftime("%Y-%m")
    return s

def safe_pct(num_series, den_series):
    num = pd.to_numeric(num_series, errors="coerce").fillna(0)
    den = pd.to_numeric(den_series, errors="coerce").fillna(0)
    res = np.where(den > 0, (num / den) * 100.0, 0.0)
    return pd.Series(res, index=num.index).astype(float).round(1)

def to_excel_bytes(df_dict):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name, df in df_dict.items():
            df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
    return output.getvalue()

# ==============================================================================
# 3. SIDEBAR NAVIGASI
# ==============================================================================
with st.sidebar:
    st.title("🚀 MV42 Command Center")
    st.caption("Area Maros – Pangkep | Divisi 5, 6, 8, 16")
    
    menu = st.radio(
        "Navigasi Utama:",
        [
            "1. Omset vs Target (All & Divisi)",
            "2. Diagnostic 13W vs 5W & Action Plan",
            "3. Weekly KPI Scorecard & Report",
            "4. Input Target Bulanan (1x/Bulan)",
            "5. Upload Data LBP.txt"
        ]
    )
    st.divider()
    if st.button("🔄 Sinkronisasi Ulang Google Sheets", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ==============================================================================
# 4. MEMUAT & MEMBERSIHKAN DATA DARI GOOGLE SHEETS
# ==============================================================================
try:
    df_trx = load_sheet("trx_harian")
    df_target = load_sheet("target_bulanan")
    df_outlet = load_sheet("master_outlet")
    df_action = load_sheet("action_log")
except Exception as e:
    st.error(f"Gagal terhubung ke Google Sheets. Pastikan nama tab sudah sesuai (`trx_harian`, `target_bulanan`, `master_outlet`, `action_log`). Detail: {e}")
    st.stop()

if not df_trx.empty:
    df_trx["kode_sales"] = df_trx["kode_sales"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    df_trx["kode_outlet"] = df_trx["kode_outlet"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    df_trx["divisi"] = df_trx["divisi"].apply(map_divisi)
    df_trx["qty_ctn"] = pd.to_numeric(df_trx["qty_ctn"], errors="coerce").fillna(0)
    df_trx["omset_netto"] = pd.to_numeric(df_trx["omset_netto"], errors="coerce").fillna(0)
    df_trx["bulan_tahun"] = df_trx["tanggal"].apply(normalize_periode)
    df_trx["tahun_minggu"] = df_trx["tahun_minggu"].astype(str).str.strip()

if not df_target.empty:
    df_target["kode_sales"] = df_target["kode_sales"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
    df_target["target_omset"] = pd.to_numeric(df_target["target_omset"], errors="coerce").fillna(0)
    df_target["divisi"] = df_target["divisi"].apply(map_divisi)

# ==============================================================================
# MODUL 1: OMSET VS TARGET (ALL & PER DIVISI)
# ==============================================================================
if menu == "1. Omset vs Target (All & Divisi)":
    st.header("📊 Monitoring Omset vs Target (All & Per Divisi)")
    
    if df_target.empty:
        st.warning("Data target masih kosong. Silakan buka Menu 4 di samping dan klik Simpan Target.")
    else:
        bulan_tersedia = sorted(df_target["bulan_tahun"].dropna().unique(), reverse=True)
        pilih_bulan = st.selectbox("Pilih Periode Bulan:", bulan_tersedia)
        
        tgt_bln = df_target[df_target["bulan_tahun"] == pilih_bulan]
        trx_bln = df_trx[df_trx["bulan_tahun"] == pilih_bulan] if not df_trx.empty else pd.DataFrame(columns=df_trx.columns)
        
        tgt_all_df = tgt_bln[tgt_bln["level_target"] == "ALL"]
        total_tgt_area = float(tgt_all_df["target_omset"].sum())
        total_act_area = float(trx_bln["omset_netto"].sum()) if not trx_bln.empty else 0.0
        gap_area = max(0.0, total_tgt_area - total_act_area)
        ach_area_pct = (total_act_area / total_tgt_area * 100.0) if total_tgt_area > 0 else 0.0
        
        col_hk1, _ = st.columns([1, 3])
        sisa_hk = col_hk1.number_input("Sisa Hari Kerja Bulan Ini:", min_value=1, max_value=31, value=24)
        daily_req = gap_area / sisa_hk if sisa_hk > 0 else gap_area
        
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Target Area All", f"Rp {total_tgt_area:,.0f}")
        k2.metric("Actual Omset MTD", f"Rp {total_act_area:,.0f}", f"{ach_area_pct:.1f}%")
        k3.metric("Gap Target Area", f"Rp {gap_area:,.0f}")
        k4.metric("Required Run Rate / Hari", f"Rp {daily_req:,.0f}/hari")
        
        st.divider()
        
        st.subheader("1️⃣ Pencapaian Omset ALL per Salesman")
        if not trx_bln.empty:
            act_sales_all = trx_bln.groupby("kode_sales", as_index=False)["omset_netto"].sum()
        else:
            act_sales_all = pd.DataFrame(columns=["kode_sales", "omset_netto"])
            
        rekap_sales = pd.merge(tgt_all_df[["kode_sales", "nama_sales", "target_omset"]], act_sales_all, on="kode_sales", how="left")
        rekap_sales["target_omset"] = pd.to_numeric(rekap_sales["target_omset"], errors="coerce").fillna(0.0)
        rekap_sales["actual_omset"] = pd.to_numeric(rekap_sales["omset_netto"], errors="coerce").fillna(0.0)
        rekap_sales.drop(columns=["omset_netto"], inplace=True)
        rekap_sales["gap"] = (rekap_sales["target_omset"] - rekap_sales["actual_omset"]).clip(lower=0.0)
        rekap_sales["ach_%"] = safe_pct(rekap_sales["actual_omset"], rekap_sales["target_omset"])
        
        st.dataframe(
            rekap_sales.style.format({"target_omset": "Rp {:,.0f}", "actual_omset": "Rp {:,.0f}", "gap": "Rp {:,.0f}", "ach_%": "{:.1f}%"}),
            use_container_width=True,
            hide_index=True
        )
        
        st.subheader("2️⃣ Pencapaian per Divisi (Area & Breakdown Salesman)")
        tgt_div_df = tgt_bln[tgt_bln["level_target"] == "DIVISI"]
        
        tgt_div_sum = tgt_div_df.groupby("divisi", as_index=False)["target_omset"].sum()
        if not trx_bln.empty:
            act_div_sum = trx_bln.groupby("divisi", as_index=False)["omset_netto"].sum()
        else:
            act_div_sum = pd.DataFrame(columns=["divisi", "omset_netto"])
            
        rekap_div = pd.merge(tgt_div_sum, act_div_sum, on="divisi", how="left")
        rekap_div["target_omset"] = pd.to_numeric(rekap_div["target_omset"], errors="coerce").fillna(0.0)
        rekap_div["actual_omset"] = pd.to_numeric(rekap_div["omset_netto"], errors="coerce").fillna(0.0)
        rekap_div.drop(columns=["omset_netto"], inplace=True)
        rekap_div["gap"] = (rekap_div["target_omset"] - rekap_div["actual_omset"]).clip(lower=0.0)
        rekap_div["ach_%"] = safe_pct(rekap_div["actual_omset"], rekap_div["target_omset"])
        
        c_div1, c_div2 = st.columns([1.3, 1])
        with c_div1:
            st.dataframe(
                rekap_div.style.format({"target_omset": "Rp {:,.0f}", "actual_omset": "Rp {:,.0f}", "gap": "Rp {:,.0f}", "ach_%": "{:.1f}%"}),
                use_container_width=True,
                hide_index=True
            )
        with c_div2:
            fig_div = px.bar(
                rekap_div.melt(id_vars="divisi", value_vars=["target_omset", "actual_omset"]),
                x="divisi", y="value", color="variable", barmode="group",
                title="Target vs Actual per Divisi",
                labels={"value": "Omset (Rp)", "divisi": "Divisi"}
            )
            st.plotly_chart(fig_div, use_container_width=True)
            
        pilih_div_detail = st.selectbox("Lihat Rincian Salesman untuk Divisi:", ["COFFEE", "CEREAL", "INSTANT FOOD", "HOMECARE"])
        tgt_sub = tgt_div_df[tgt_div_df["divisi"] == pilih_div_detail]
        if not trx_bln.empty:
            act_sub = trx_bln[trx_bln["divisi"] == pilih_div_detail].groupby("kode_sales", as_index=False)["omset_netto"].sum()
        else:
            act_sub = pd.DataFrame(columns=["kode_sales", "omset_netto"])
        
        detail_sales_div = pd.merge(tgt_sub[["kode_sales", "nama_sales", "target_omset"]], act_sub, on="kode_sales", how="left")
        detail_sales_div["target_omset"] = pd.to_numeric(detail_sales_div["target_omset"], errors="coerce").fillna(0.0)
        detail_sales_div["actual_omset"] = pd.to_numeric(detail_sales_div["omset_netto"], errors="coerce").fillna(0.0)
        detail_sales_div.drop(columns=["omset_netto"], inplace=True)
        detail_sales_div["gap"] = (detail_sales_div["target_omset"] - detail_sales_div["actual_omset"]).clip(lower=0.0)
        detail_sales_div["ach_%"] = safe_pct(detail_sales_div["actual_omset"], detail_sales_div["target_omset"])
        
        st.dataframe(
            detail_sales_div.style.format({"target_omset": "Rp {:,.0f}", "actual_omset": "Rp {:,.0f}", "gap": "Rp {:,.0f}", "ach_%": "{:.1f}%"}),
            use_container_width=True,
            hide_index=True
        )

# ==============================================================================
# MODUL 2: DIAGNOSTIC 13W VS 5W & AUTO ACTION PLAN
# ==============================================================================
elif menu == "2. Diagnostic 13W vs 5W & Action Plan":
    st.header("🔍 Diagnostic Engine: History 13-Week vs 5-Week & Root-Cause")
    
    if df_trx.empty:
        st.warning("Database transaksi masih kosong. Silakan unggah data transaksi di Menu 5.")
    else:
        all_weeks = sorted(df_trx["tahun_minggu"].dropna().unique())
        w_13 = all_weeks[-13:] if len(all_weeks) >= 13 else all_weeks
        w_5 = all_weeks[-5:] if len(all_weeks) >= 5 else all_weeks
        
        n_13 = max(1, len(w_13))
        n_5 = max(1, len(w_5))
        
        st.info(f"📅 **Rentang Analisis:** 13W = `{w_13[0]} s/d {w_13[-1]}` ({n_13} minggu) | 5W = `{w_5[0]} s/d {w_5[-1]}` ({n_5} minggu)")
        
        df_13 = df_trx[df_trx["tahun_minggu"].isin(w_13)]
        df_5 = df_trx[df_trx["tahun_minggu"].isin(w_5)]
        
        def calc_13v5(group_cols):
            g13 = df_13.groupby(group_cols, as_index=False).agg(omset_13w=("omset_netto", "sum"), ctn_13w=("qty_ctn", "sum"), freq_13w=("tahun_minggu", "nunique"))
            g5 = df_5.groupby(group_cols, as_index=False).agg(omset_5w=("omset_netto", "sum"), ctn_5w=("qty_ctn", "sum"), freq_5w=("tahun_minggu", "nunique"))
            m = pd.merge(g13, g5, on=group_cols, how="outer").fillna(0)
            m["avg_13w"] = pd.to_numeric(m["omset_13w"], errors="coerce").fillna(0) / n_13
            m["avg_5w"] = pd.to_numeric(m["omset_5w"], errors="coerce").fillna(0) / n_5
            m["diff_rp"] = m["avg_5w"] - m["avg_13w"]
            var_raw = np.where(m["avg_13w"] > 0, (m["diff_rp"] / m["avg_13w"]) * 100.0, 100.0)
            m["var_%"] = pd.Series(var_raw, index=m.index).astype(float).round(1)
            m["status"] = np.where(m["var_%"] <= -10, "🔴 TURUN", np.where(m["var_%"] >= 5, "🟢 NAIK", "🟡 STAGNAN"))
            return m.sort_values("diff_rp", ascending=True)

        st.subheader("1️⃣ Level 1: Performa 13W vs 5W per Subbrand")
        diag_sb = calc_13v5(["divisi", "subbrand"])
        st.dataframe(
            diag_sb[["status", "divisi", "subbrand", "avg_13w", "avg_5w", "diff_rp", "var_%"]].style.format({
                "avg_13w": "Rp {:,.0f}", "avg_5w": "Rp {:,.0f}", "diff_rp": "Rp {:+,.0f}", "var_%": "{:+.1f}%"
            }),
            use_container_width=True,
            hide_index=True
        )
        
        st.subheader("2️⃣ Level 2: Bedah per Produk (SKU)")
        sb_list = sorted(diag_sb["subbrand"].dropna().unique().tolist())
        pilih_sb = st.selectbox("Pilih Subbrand untuk melihat Produk/SKU yang naik atau turun:", sb_list)
        
        diag_prd = calc_13v5(["subbrand", "kode_produk", "nama_produk"])
        diag_prd_sub = diag_prd[diag_prd["subbrand"] == pilih_sb]
        st.dataframe(
            diag_prd_sub[["status", "kode_produk", "nama_produk", "avg_13w", "avg_5w", "diff_rp", "var_%"]].style.format({
                "avg_13w": "Rp {:,.0f}", "avg_5w": "Rp {:,.0f}", "diff_rp": "Rp {:+,.0f}", "var_%": "{:+.1f}%"
            }),
            use_container_width=True,
            hide_index=True
        )
        
        st.subheader(f"3️⃣ Level 3: Outlet Penyumbang Penurunan ({pilih_sb}) & Akar Masalah")
        df_13_sb = df_13[df_13["subbrand"] == pilih_sb]
        df_5_sb = df_5[df_5["subbrand"] == pilih_sb]
        
        o13 = df_13_sb.groupby(["kode_outlet", "nama_outlet", "nama_sales"], as_index=False).agg(
            omset_13w=("omset_netto", "sum"), ctn_13w=("qty_ctn", "sum"), wk_beli_13w=("tahun_minggu", "nunique")
        )
        o5 = df_5_sb.groupby(["kode_outlet", "nama_outlet", "nama_sales"], as_index=False).agg(
            omset_5w=("omset_netto", "sum"), ctn_5w=("qty_ctn", "sum"), wk_beli_5w=("tahun_minggu", "nunique")
        )
        diag_out = pd.merge(o13, o5, on=["kode_outlet", "nama_outlet", "nama_sales"], how="outer").fillna(0)
        diag_out["avg_13w"] = pd.to_numeric(diag_out["omset_13w"], errors="coerce").fillna(0) / n_13
        diag_out["avg_5w"] = pd.to_numeric(diag_out["omset_5w"], errors="coerce").fillna(0) / n_5
        diag_out["diff_rp"] = diag_out["avg_5w"] - diag_out["avg_13w"]
        
        def diagnose_outlet(row):
            if row["omset_5w"] == 0 and row["omset_13w"] > 0:
                return "Stop Buying (0 Order 5W)", f"Wajib kunjungi toko, cek stok kompetitor & tawarkan promo {pilih_sb}"
            elif row["wk_beli_5w"] < (row["wk_beli_13w"] * (n_5 / n_13) * 0.6):
                return "Frekuensi Order Turun", f"Kunci jadwal repeat order mingguan & pastikan stok {pilih_sb} tersedia"
            elif (row["ctn_5w"] / max(1, row["wk_beli_5w"])) < (row["ctn_13w"] / max(1, row["wk_beli_13w"])) * 0.8:
                return "Drop Size / Qty Menyusut", f"Dorong pengambilan tier strata / bundling untuk naikkan qty {pilih_sb}"
            else:
                return "Normal / Tumbuh", "Pertahankan display & ketersediaan stok"
                
        diag_res = diag_out.apply(diagnose_outlet, axis=1)
        diag_out["akar_masalah"] = [r[0] for r in diag_res]
        diag_out["rekomendasi_action"] = [r[1] for r in diag_res]
        
        dropping_outlets = diag_out[diag_out["diff_rp"] < 0].sort_values("diff_rp", ascending=True)
        st.dataframe(
            dropping_outlets[["kode_outlet", "nama_outlet", "nama_sales", "avg_13w", "avg_5w", "diff_rp", "akar_masalah", "rekomendasi_action"]].head(20).style.format({
                "avg_13w": "Rp {:,.0f}", "avg_5w": "Rp {:,.0f}", "diff_rp": "Rp {:+,.0f}"
            }),
            use_container_width=True,
            hide_index=True
        )
        
        with st.expander("📝 Simpan Temuan ke Daftar Action Plan Salesman"):
            if not dropping_outlets.empty:
                pilih_toko_act = st.selectbox("Pilih Outlet Bermasalah:", dropping_outlets["nama_outlet"].tolist())
                row_act = dropping_outlets[dropping_outlets["nama_outlet"] == pilih_toko_act].iloc[0]
                
                act_input = st.text_input("Instruksi Action Plan:", value=row_act["rekomendasi_action"])
                if st.button("💾 Simpan Action Plan ke Database"):
                    new_act = pd.DataFrame([{
                        "tanggal_log": datetime.now().strftime("%Y-%m-%d"),
                        "minggu_ke": all_weeks[-1],
                        "kode_outlet": row_act["kode_outlet"],
                        "nama_outlet": row_act["nama_outlet"],
                        "masalah_terdeteksi": f"[{pilih_sb}] {row_act['akar_masalah']}",
                        "action_plan": act_input,
                        "pic_sales": row_act["nama_sales"],
                        "status": "Open"
                    }])
                    updated_act = pd.concat([df_action, new_act], ignore_index=True)
                    save_sheet("action_log", updated_act)
                    st.success(f"Action plan untuk {row_act['nama_outlet']} (PIC: {row_act['nama_sales']}) berhasil disimpan!")

# ==============================================================================
# MODUL 3: WEEKLY KPI SCORECARD & REPORT GENERATOR
# ==============================================================================
elif menu == "3. Weekly KPI Scorecard & Report":
    st.header("📋 Weekly KPI Scorecard & Laporan Mingguan")
    
    if df_trx.empty:
        st.warning("Belum ada data transaksi mingguan.")
    else:
        weeks_list = sorted(df_trx["tahun_minggu"].dropna().unique(), reverse=True)
        pilih_wk = st.selectbox("Pilih Minggu Laporan:", weeks_list)
        
        df_wk = df_trx[df_trx["tahun_minggu"] == pilih_wk]
        bln_wk = df_wk["bulan_tahun"].mode()[0]
        
        tgt_bln_val = float(df_target[(df_target["bulan_tahun"] == bln_wk) & (df_target["level_target"] == "ALL")]["target_omset"].sum()) if not df_target.empty else 0.0
        tgt_wk_val = tgt_bln_val / 4.33
        
        wk_omset = float(df_wk["omset_netto"].sum())
        wk_ctn = float(df_wk["qty_ctn"].sum())
        wk_oa = df_wk[df_wk["omset_netto"] > 0]["kode_outlet"].nunique()
        wk_ec = df_wk.groupby(["tahun_minggu", "kode_outlet"]).ngroups
        wk_sku_per_toko = df_wk.groupby("kode_outlet")["kode_produk"].nunique().mean() if wk_oa > 0 else 0.0
        wk_drop_size = wk_omset / wk_ec if wk_ec > 0 else 0.0
        wk_ach_pct = (wk_omset / tgt_wk_val * 100.0) if tgt_wk_val > 0 else 0.0
        
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Omset Weekly", f"Rp {wk_omset:,.0f}", f"{wk_ach_pct:.1f}% vs Est. Tgt Wk")
        c2.metric("Volume (CTN)", f"{wk_ctn:,.0f} Ctn")
        c3.metric("Outlet Active (OA)", f"{wk_oa} Toko")
        c4.metric("Effective Call (EC)", f"{wk_ec} Call")
        c5.metric("Avg SKU / Toko (MHS)", f"{wk_sku_per_toko:.1f} SKU")
        c6.metric("Avg Drop Size / Call", f"Rp {wk_drop_size:,.0f}")
        
        st.divider()
        
        st.subheader(f"Rapor KPI Salesman — {pilih_wk}")
        kpi_sales = df_wk.groupby(["kode_sales", "nama_sales"], as_index=False).agg(
            omset_wk=("omset_netto", "sum"),
            ctn_wk=("qty_ctn", "sum"),
            oa_wk=("kode_outlet", "nunique"),
            ec_wk=("kode_outlet", "count"),
            avg_sku=("kode_produk", lambda x: x.nunique() / max(1, df_wk.loc[x.index, "kode_outlet"].nunique()))
        )
        
        if not df_target.empty:
            tgt_s = df_target[(df_target["bulan_tahun"] == bln_wk) & (df_target["level_target"] == "ALL")][["kode_sales", "target_omset"]]
            kpi_sales = pd.merge(kpi_sales, tgt_s, on="kode_sales", how="left").fillna(0)
            kpi_sales["kontribusi_ke_tgt_bln_%"] = safe_pct(kpi_sales["omset_wk"], kpi_sales["target_omset"])
            
        st.dataframe(kpi_sales, use_container_width=True, hide_index=True)
        
        st.subheader(f"Pencapaian per Divisi — {pilih_wk}")
        kpi_div = df_wk.groupby("divisi", as_index=False).agg(
            omset_wk=("omset_netto", "sum"),
            ctn_wk=("qty_ctn", "sum"),
            oa_wk=("kode_outlet", "nunique")
        )
        st.dataframe(kpi_div, use_container_width=True, hide_index=True)
        
        col_rep1, col_rep2 = st.columns([2, 1])
        with col_rep1:
            st.subheader("📲 Format Laporan Weekly (Siap Kirim)")
            rep_txt = f"""*WEEKLY KPI REPORT — AREA MAROS PANGKEP*
Periode: *{pilih_wk}*

1. *SUMMARY KPI AREA*
• Omset Weekly: Rp {wk_omset:,.0f} ({wk_ach_pct:.1f}% dari pacing mingguan)
• Volume: {wk_ctn:,.0f} Ctn
• Outlet Active (OA): {wk_oa} Toko | Effective Call (EC): {wk_ec} Call
• Avg SKU/Toko: {wk_sku_per_toko:.1f} SKU | Drop Size: Rp {wk_drop_size:,.0f}

2. *PERFORMA PER DIVISI*
"""
            for _, r in kpi_div.iterrows():
                rep_txt += f"• {r['divisi']}: Rp {r['omset_wk']:,.0f} ({r['ctn_wk']:,.0f} Ctn | {r['oa_wk']} OA)\n"
                
            rep_txt += "\n3. *HIGHLIGHT SALESMAN*\n"
            for _, r in kpi_sales.sort_values("omset_wk", ascending=False).iterrows():
                rep_txt += f"• {r['nama_sales']}: Rp {r['omset_wk']:,.0f} | OA: {r['oa_wk']} | Avg SKU: {r['avg_sku']:.1f}\n"
                
            st.code(rep_txt, language="markdown")
            
        with col_rep2:
            st.subheader("📥 Export Excel Weekly")
            excel_bytes = to_excel_bytes({
                "KPI_Salesman": kpi_sales,
                "KPI_Divisi": kpi_div,
                "Raw_Weekly": df_wk
            })
            st.download_button(
                label="Unduh Laporan Weekly (.xlsx)",
                data=excel_bytes,
                file_name=f"Weekly_KPI_MarosPangkep_{pilih_wk}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary"
            )

# ==============================================================================
# MODUL 4: INPUT TARGET BULANAN (1X PER BULAN)
# ==============================================================================
elif menu == "4. Input Target Bulanan (1x/Bulan)":
    st.header("🎯 Input Target Bulanan per Salesman (ALL & Divisi)")
    st.markdown("Masukkan target cukup **1 kali di awal bulan**. Sistem otomatis menghitung Total Target Area All dan Total Target per Divisi.")
    
    bulan_input = st.text_input("Periode Bulan (Format YYYY-MM):", value="2026-12")
    
    if not df_target.empty and bulan_input in df_target["bulan_tahun"].values:
        df_edit_src = df_target[df_target["bulan_tahun"] == bulan_input].copy()
    else:
        st.info(f"Belum ada data target tersimpan untuk `{bulan_input}`. Menampilkan template struktur salesman:")
        df_edit_src = pd.DataFrame(DEFAULT_TARGETS_2026_12)
        df_edit_src["bulan_tahun"] = bulan_input

    edited_target = st.data_editor(
        df_edit_src,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "level_target": st.column_config.SelectboxColumn("Level Target", options=["ALL", "DIVISI"], required=True),
            "divisi": st.column_config.SelectboxColumn("Divisi", options=["ALL", "COFFEE", "CEREAL", "INSTANT FOOD", "HOMECARE"], required=True),
            "target_omset": st.column_config.NumberColumn("Target Omset (Rp)", min_value=0, step=100000, format="%d")
        }
    )
    
    tot_all_preview = pd.to_numeric(edited_target[edited_target["level_target"] == "ALL"]["target_omset"], errors="coerce").fillna(0).sum()
    tot_div_preview = pd.to_numeric(edited_target[edited_target["level_target"] == "DIVISI"]["target_omset"], errors="coerce").fillna(0).sum()
    st.caption(f"Preview Total Target ALL Salesman: **Rp {tot_all_preview:,.0f}** | Total Target Divisi (4 Divisi): **Rp {tot_div_preview:,.0f}**")
    
    if st.button("💾 Simpan Target Bulanan ke Google Sheets", type="primary"):
        with st.spinner("Menyimpan target ke Google Sheets..."):
            df_other_months = df_target[df_target["bulan_tahun"] != bulan_input] if not df_target.empty else pd.DataFrame()
            df_target_final = pd.concat([df_other_months, edited_target], ignore_index=True)
            save_sheet("target_bulanan", df_target_final)
            st.success(f"Target periode `{bulan_input}` berhasil disimpan secara permanen!")

# ==============================================================================
# MODUL 5: UPLOAD & PARSER LBP.TXT
# ==============================================================================
elif menu == "5. Upload Data LBP.txt":
    st.header("📤 Upload & Sinkronisasi File Mentah `lbp.txt`")
    
    uploaded_file = st.file_uploader("Unggah file lbp.txt (atau .csv / .tsv)", type=["txt", "csv", "tsv"])
    
    if uploaded_file is not None:
        try:
            raw_text = uploaded_file.getvalue().decode("utf-8", errors="ignore")
            sample_lines = [line for line in raw_text.splitlines() if line.strip()][:5]
            
            with st.expander("👁️ Lihat 5 Baris Pertama File Mentah"):
                for i, l in enumerate(sample_lines):
                    st.text(f"Baris {i+1}: {l}")
                    
            first_line = sample_lines[0] if sample_lines else ""
            default_sep = "|" if "|" in first_line else ("\t" if "\t" in first_line else ";")
            sep_choice = st.selectbox("Pemisah Kolom (Delimiter):", ["|", "\t", ";", ","], index=["|", "\t", ";", ","].index(default_sep))
            has_header = st.checkbox("Baris pertama adalah nama kolom (Header)", value=True)
            
            df_raw = pd.read_csv(
                io.StringIO(raw_text),
                sep=sep_choice,
                header=0 if has_header else None,
                dtype=str,
                on_bad_lines="skip"
            ).dropna(how="all")
            df_raw.columns = [str(c).strip() for c in df_raw.columns]
            
            st.subheader("Pemetaan Kolom `lbp.txt` ke Database")
            cols = df_raw.columns.tolist()
            
            def guess_col(keywords, fallback_idx=0):
                for idx, c in enumerate(cols):
                    if any(k == c.lower() or k in c.lower() for k in keywords):
                        return idx
                return min(fallback_idx, len(cols) - 1)

            m1, m2, m3, m4 = st.columns(4)
            c_periode = m1.selectbox("Kolom PERIODE (Bulan):", cols, index=guess_col(["periode", "bulan", "period", "tgl"], 0))
            c_week = m2.selectbox("Kolom MINGGU / WEEK:", cols, index=guess_col(["week", "minggu", "wk", "pekan"], 1))
            c_kdsales = m3.selectbox("Kolom KODESALES (706xxx/924xxx):", cols, index=guess_col(["kodesales", "kd_sales", "salescode"], 2))
            c_nmsales = m4.selectbox("Kolom NAMASALES:", cols, index=guess_col(["namasales", "salesman", "nm_sales"], 3))
            
            m5, m6, m7, m8 = st.columns(4)
            c_kdout = m5.selectbox("Kolom KODEOUTLET:", cols, index=guess_col(["kodeoutlet", "kd_outlet", "custid", "kodecust"], 4))
            c_nmout = m6.selectbox("Kolom NAMAOUTLET:", cols, index=guess_col(["namaoutlet", "namacust", "outlet", "toko"], 5))
            c_div = m7.selectbox("Kolom DIVISI (5/6/8/16):", cols, index=guess_col(["divisi", "div", "kddiv"], 6))
            c_sb = m8.selectbox("Kolom SUBBRAND:", cols, index=guess_col(["subbrand", "brand"], 7))
            
            m9, m10, m11, m12 = st.columns(4)
            c_kdprd = m9.selectbox("Kolom KODEPRODUK:", cols, index=guess_col(["kodeproduk", "kd_prd", "pcode", "sku"], 8))
            c_prd = m10.selectbox("Kolom NAMAPRODUK:", cols, index=guess_col(["namaproduk", "nama_produk", "item", "barang"], 9))
            c_qty = m11.selectbox("Kolom QTY (Karton):", cols, index=guess_col(["qty", "ctn", "karton", "dus"], 10))
            c_omset = m12.selectbox("Kolom OMSET NETTO (Rupiah):", cols, index=guess_col(["netto", "omset", "value", "total", "rp", "amount"], 11))
            
            periode_norm = df_raw[c_periode].apply(normalize_periode)
            tahun_str = periode_norm.str[:4]
            week_num = df_raw[c_week].astype(str).str.extract(r"(\d+)")[0].fillna("0").str.zfill(2)
            tahun_minggu_norm = tahun_str + "-W" + week_num
            
            df_mapped = pd.DataFrame({
                "tanggal": periode_norm,
                "tahun_minggu": tahun_minggu_norm,
                "kode_sales": df_raw[c_kdsales].astype(str).str.strip(),
                "nama_sales": df_raw[c_nmsales].astype(str).str.strip(),
                "kode_outlet": df_raw[c_kdout].astype(str).str.strip(),
                "nama_outlet": df_raw[c_nmout].astype(str).str.strip(),
                "channel": "GT",
                "divisi": df_raw[c_div].apply(map_divisi),
                "subbrand": df_raw[c_sb].astype(str).str.strip(),
                "kode_produk": df_raw[c_kdprd].astype(str).str.strip(),
                "nama_produk": df_raw[c_prd].astype(str).str.strip(),
                "qty_ctn": pd.to_numeric(df_raw[c_qty].astype(str).str.replace(",", ""), errors="coerce").fillna(0),
                "omset_netto": pd.to_numeric(df_raw[c_omset].astype(str).str.replace(",", ""), errors="coerce").fillna(0),
            })
            
            df_mapped["id_unik"] = (
                df_mapped["tanggal"] + "_" + df_mapped["tahun_minggu"] + "_" +
                df_mapped["kode_sales"] + "_" + df_mapped["kode_outlet"] + "_" +
                df_mapped["kode_produk"] + "_" + df_mapped["omset_netto"].astype(int).astype(str)
            )
            
            st.divider()
            if st.button("💾 Proses & Simpan Permanen ke Google Sheets", type="primary", use_container_width=True):
                with st.spinner("Menyaring duplikat & menyimpan ke Google Sheets..."):
                    existing_ids = set(df_trx["id_unik"].tolist()) if not df_trx.empty else set()
                    df_new_only = df_mapped[~df_mapped["id_unik"].isin(existing_ids)]
                    
                    if df_new_only.empty:
                        st.info("Semua transaksi dalam file ini sudah tersimpan di database (0 baris baru).")
                    else:
                        cols_save = ["id_unik", "tanggal", "tahun_minggu", "kode_sales", "nama_sales", "kode_outlet", "nama_outlet", "channel", "divisi", "subbrand", "kode_produk", "nama_produk", "qty_ctn", "omset_netto"]
                        df_old_clean = df_trx[cols_save] if not df_trx.empty else pd.DataFrame(columns=cols_save)
                        df_combined = pd.concat([df_old_clean, df_new_only[cols_save]], ignore_index=True)
                        save_sheet("trx_harian", df_combined)
                        st.success(f"✅ Berhasil menyimpan **{len(df_new_only)}** transaksi baru ke tab `trx_harian`!")
            
            st.subheader(f"Pratinjau Data Terkonversi ({len(df_mapped):,} Baris Siap Simpan)")
            st.dataframe(df_mapped.head(10), use_container_width=True)
            
        except Exception as e:
            st.error(f"Terjadi kendala saat memproses file lbp.txt: {e}")
