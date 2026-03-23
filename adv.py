import streamlit as st
import pandas as pd
import io

st.set_page_config(
    page_title="Flipkart Advertising Support",
    page_icon="📢",
    layout="wide",
)

st.title("📢 Flipkart Advertising Support Report Processor")
st.markdown(
    "Upload the two required files to calculate **Ad Spend per Brand** "
    "from your Flipkart campaign data."
)

# ── File Uploaders ──────────────────────────────────────────────────────────
st.header("📁 Step 1: Upload Input Files")

col1, col2 = st.columns(2)
with col1:
    campaign_file = st.file_uploader(
        "Campaign CSV file  (e.g. Campaign306667216424625704.csv)",
        type=["csv"],
        key="campaign",
    )
with col2:
    lookup_file = st.file_uploader(
        "Campaign & Brand Lookup  (flipkart Advertisemnt Cam & Brand.xlsx)",
        type=["xlsx"],
        key="lookup",
    )

# ── Processing ──────────────────────────────────────────────────────────────
if campaign_file and lookup_file:
    st.header("⚙️ Step 2: Processing Data")

    # ── Read Campaign CSV (skip 2 metadata rows) ────────────────────────────
    with st.spinner("Reading Campaign CSV..."):
        df = pd.read_csv(campaign_file, skiprows=2)
        raw_rows = df.shape[0]

    # ── Clean & filter Ad Spend ─────────────────────────────────────────────
    with st.spinner("Cleaning Ad Spend data..."):
        df["Ad Spend"] = pd.to_numeric(df["Ad Spend"], errors="coerce")
        df = df[df["Ad Spend"].notna() & (df["Ad Spend"] != 0)]
        filtered_rows = df.shape[0]

    # ── Read Lookup file & map Brand ────────────────────────────────────────
    with st.spinner("Reading lookup file and mapping brands..."):
        lookup_df = pd.read_excel(lookup_file)
        lookup_df.columns = lookup_df.columns.str.strip()

        mapping = dict(zip(lookup_df["Campaign Name"], lookup_df["Brand"]))

        df.insert(
            df.columns.get_loc("Campaign Name") + 1,
            "Brand",
            df["Campaign Name"].map(mapping),
        )

    # ── Build Pivot ─────────────────────────────────────────────────────────
    with st.spinner("Building pivot table..."):
        pivot = (
            df.pivot_table(index="Brand", values="Ad Spend", aggfunc="sum")
            .reset_index()
            .sort_values("Ad Spend", ascending=False)
        )

        grand_total = pd.DataFrame(
            {"Brand": ["Grand Total"], "Ad Spend": [pivot["Ad Spend"].sum()]}
        )
        pivot_with_total = pd.concat([pivot, grand_total], ignore_index=True)

    st.success("✅ Processing complete!")

    # ── KPI Summary ─────────────────────────────────────────────────────────
    st.header("📊 Step 3: Summary")

    total_spend = pivot["Ad Spend"].sum()
    brands_matched = df["Brand"].notna().sum()
    brands_unmatched = df["Brand"].isna().sum()
    num_brands = pivot["Brand"].nunique()

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Rows (Raw)", raw_rows)
    k2.metric("Rows with Ad Spend", filtered_rows)
    k3.metric("Unique Brands", num_brands)
    k4.metric("Total Ad Spend (₹)", f"₹{total_spend:,.0f}")

    if brands_unmatched > 0:
        st.warning(
            f"⚠️ {brands_unmatched} row(s) could not be matched to a brand. "
            "Check that all Campaign Names exist in the lookup file."
        )

    # ── Tabs ────────────────────────────────────────────────────────────────
    st.header("📋 Step 4: Detailed Data")
    tab1, tab2, tab3 = st.tabs([
        "Brand-wise Ad Spend (Pivot)",
        "Campaign Raw Data",
        "Unmatched Campaigns",
    ])

    # ── Tab 1 : Pivot ───────────────────────────────────────────────────────
    with tab1:
        st.subheader("Ad Spend by Brand — with Grand Total")

        last_idx = len(pivot_with_total) - 1

        def highlight_pivot(row):
            if row.name == last_idx:
                return ["background-color: #1f3864; color: white; font-weight: bold"] * len(row)
            return ["background-color: #d4edda"] * len(row)

        styled_pivot = pivot_with_total.style.apply(highlight_pivot, axis=1).format(
            {"Ad Spend": "₹{:,.0f}"}
        )
        st.dataframe(styled_pivot, use_container_width=True, hide_index=True)

        buf1 = io.BytesIO()
        pivot_with_total.to_excel(buf1, index=False)
        st.download_button(
            "⬇️ Download Brand Pivot",
            buf1.getvalue(),
            "flipkart_adspend_by_brand.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    # ── Tab 2 : Raw Campaign Data ────────────────────────────────────────────
    with tab2:
        st.subheader(f"Campaign Data — {filtered_rows} rows (after filtering zero Ad Spend)")

        # Optional brand filter
        brands = sorted(df["Brand"].dropna().unique().tolist())
        selected_brands = st.multiselect(
            "Filter by Brand", brands, default=[], key="brand_filter"
        )
        display_df = df[df["Brand"].isin(selected_brands)] if selected_brands else df

        st.dataframe(display_df.reset_index(drop=True), use_container_width=True)

        buf2 = io.BytesIO()
        df.to_excel(buf2, index=False)
        st.download_button(
            "⬇️ Download Campaign Data",
            buf2.getvalue(),
            "flipkart_campaign_cleaned.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    # ── Tab 3 : Unmatched Campaigns ──────────────────────────────────────────
    with tab3:
        unmatched_df = df[df["Brand"].isna()][["Campaign Name", "Ad Spend"]].copy()
        unmatched_df["Ad Spend"] = unmatched_df["Ad Spend"].fillna(0)

        if unmatched_df.empty:
            st.success("✅ All campaigns were successfully matched to a brand!")
        else:
            st.warning(f"{len(unmatched_df)} campaign(s) have no matching brand in the lookup file.")
            st.dataframe(unmatched_df.reset_index(drop=True), use_container_width=True)

            buf3 = io.BytesIO()
            unmatched_df.to_excel(buf3, index=False)
            st.download_button(
                "⬇️ Download Unmatched Campaigns",
                buf3.getvalue(),
                "flipkart_unmatched_campaigns.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

else:
    st.info("👆 Please upload both files above to begin processing.")
    with st.expander("ℹ️ What does this app do?"):
        st.markdown("""
This tool converts the **Flipkart Advertising Support** notebook into an interactive app:

1. **Campaign CSV** — Flipkart campaign report. First 2 rows are metadata and are skipped automatically.
   Rows with zero or missing **Ad Spend** are filtered out.

2. **Campaign & Brand Lookup (Excel)** — Maps each **Campaign Name** to a **Brand**
   (like a VLOOKUP). Must have columns: `Campaign Name` and `Brand`.

3. **Brand Pivot** — Sums `Ad Spend` per Brand with a **Grand Total** row at the bottom.

4. **Unmatched Campaigns** — Highlights any campaigns that couldn't be matched to a brand
   so you can update your lookup file.

**Downloads available:**
- 📥 Brand-wise Ad Spend pivot (Excel)
- 📥 Full cleaned campaign data (Excel)
- 📥 Unmatched campaigns list (Excel)
        """)