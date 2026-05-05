import streamlit as st
import pandas as pd
from sqlalchemy import text
from db import get_engine
from datetime import datetime, timedelta


def highlight_inventory(row):
    if row["Quantity"] == 0:
        return ["background-color:#ff4d4d; color:white"] * len(row)
    elif row["Low_Stock"]:
        return ["background-color:#ffcccc"] * len(row)
    elif row["Quantity"] > 100:
        return ["background-color:#ccffcc"] * len(row)
    elif pd.notnull(row["expiry_date"]) and row["expiry_date"] <= (datetime.now().date() + timedelta(days=7)):
        return ["background-color:#fff3cd"] * len(row)
    return [""] * len(row)


def show_inventory(role):
    st.title("📦 Inventory Management")
    engine = get_engine()

    if "success_msg" in st.session_state:
        st.success(st.session_state.pop("success_msg"))
    if "error_msg" in st.session_state:
        st.error(st.session_state.pop("error_msg"))

    # ── Load Data ─────────────────────────────────────────────────────────────
    query = """
        SELECT
            i.id           AS Inventory_id,
            p.name         AS Product_Name,
            i.quantity     AS Quantity,
            i.low_stock_threshold,
            i.expiry_date,
            i.last_updated
        FROM inventory i
        JOIN product_variants v ON i.variant_id = v.id
        JOIN products p         ON v.product_id  = p.id
    """
    df = pd.read_sql(query, engine)
    df["Low_Stock"] = df["Quantity"] < df["low_stock_threshold"]

    # ── Summary Metrics ───────────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("⚠️ Low Stock",    int(df["Low_Stock"].sum()))
    col2.metric("❌ Out of Stock", int((df["Quantity"] == 0).sum()))
    col3.metric("✅ High Stock",   int((df["Quantity"] > 100).sum()))
    col4.metric("📅 With Expiry",  int(df["expiry_date"].notnull().sum()))

    st.markdown("---")

    # ── Filters ───────────────────────────────────────────────────────────────
    st.subheader("🔽 Filters")
    col1, col2 = st.columns(2)
    with col1:
        show_low_stock   = st.checkbox("⚠️ Low Stock")
        show_out         = st.checkbox("❌ Out of Stock")
    with col2:
        show_high        = st.checkbox("✅ High Stock")
        show_expiring    = st.checkbox("📅 Expiring Soon (7 days)")

    filtered_df = df.copy()
    if show_low_stock:
        filtered_df = filtered_df[filtered_df["Low_Stock"]]
    if show_out:
        filtered_df = filtered_df[filtered_df["Quantity"] == 0]
    if show_high:
        filtered_df = filtered_df[filtered_df["Quantity"] > 100]
    if show_expiring:
        today = datetime.today().date()
        soon  = today + timedelta(days=7)
        filtered_df = filtered_df[
            filtered_df["expiry_date"].notnull() &
            (filtered_df["expiry_date"].apply(
                lambda x: x.date() if hasattr(x, "date") else x
            ) <= soon)
        ]

    st.subheader(f"📋 Inventory Table ({len(filtered_df)} items)")
    st.dataframe(
        filtered_df.style.apply(highlight_inventory, axis=1),
        use_container_width=True
    )

    st.markdown("---")

    # ── Update Stock (admin & manager only) ───────────────────────────────────
    if role in ("admin", "manager"):
        st.subheader("🔄 Update Stock")
        df["label"] = df["Product_Name"] + " (" + df["Inventory_id"] + ")"
        selected_label = st.selectbox("Select Item", df["label"])
        selected_id    = df[df["label"] == selected_label]["Inventory_id"].values[0]
        operation      = st.selectbox("Operation", ["Add Stock", "Reduce Stock"])
        qty            = st.number_input("Enter Quantity", min_value=1, step=1)

        if st.button("✅ Update Stock"):
            try:
                with engine.begin() as conn:
                    result = conn.execute(
                        text("SELECT quantity FROM inventory WHERE id=:id"),
                        {"id": selected_id}
                    ).fetchone()
                    if result is None:
                        st.error("Item not found.")
                        st.stop()
                    current_qty = result[0]
                    next_qty    = current_qty + qty if operation == "Add Stock" else current_qty - qty
                    if next_qty < 0:
                        st.error("Stock cannot be negative.")
                        st.stop()
                    conn.execute(
                        text("UPDATE inventory SET quantity=:qty WHERE id=:id"),
                        {"qty": next_qty, "id": selected_id}
                    )
                st.session_state["success_msg"] = f"✅ Stock updated to {next_qty} units."
                st.rerun()
            except Exception as e:
                st.error(f"Error: {e}")
    else:
        st.info("🔒 Stock updates are restricted to Admin and Manager roles.")
