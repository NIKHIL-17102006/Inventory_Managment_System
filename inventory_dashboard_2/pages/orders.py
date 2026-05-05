import streamlit as st
import pandas as pd
from sqlalchemy import text
from db import get_engine


def show_orders(role):
    st.title("📋 Order History")
    engine = get_engine()

    if "success_msg" in st.session_state:
        st.success(st.session_state.pop("success_msg"))

    # ── All Orders ────────────────────────────────────────────────────────────
    orders_df = pd.read_sql("""
        SELECT
            so.id           AS Order_ID,
            c.name          AS Customer,
            so.status       AS Status,
            so.total_amount AS Amount,
            so.order_date   AS Date
        FROM sales_orders so
        JOIN customers c ON so.customer_id = c.id
        ORDER BY so.order_date DESC
    """, engine)

    st.subheader(f"📋 All Orders ({len(orders_df)} total)")
    st.dataframe(orders_df, use_container_width=True)

    if orders_df.empty:
        st.info("No orders found.")
        return

    st.markdown("---")

    # ── Order Detail ──────────────────────────────────────────────────────────
    st.subheader("🔍 Order Detail")
    selected_order = st.selectbox("Select Order ID", orders_df["Order_ID"])

    items_df = pd.read_sql(
        text("""
            SELECT
                soi.id          AS Item_ID,
                p.name          AS Product,
                soi.quantity    AS Qty,
                soi.unit_price  AS Unit_Price,
                (soi.quantity * soi.unit_price) AS Total
            FROM sales_order_items soi
            JOIN product_variants v ON soi.variant_id = v.id
            JOIN products p         ON v.product_id   = p.id
            WHERE soi.order_id = :oid
        """),
        engine,
        params={"oid": selected_order}
    )
    st.dataframe(items_df, use_container_width=True)

    order_row    = orders_df[orders_df["Order_ID"] == selected_order].iloc[0]
    base_amount  = float(order_row["Amount"])
    current_status = order_row["Status"]

    col1, col2 = st.columns(2)
    col1.metric("Base Amount", f"₹{base_amount:.2f}")
    col2.metric("Status", current_status.capitalize())

    # ── Complete Order (admin & manager only) ─────────────────────────────────
    if role in ("admin", "manager"):
        if current_status != "completed":
            st.markdown("---")
            st.subheader("✅ Complete Order")
            discount      = st.slider("Discount (%)", min_value=0, max_value=20, step=1)
            discount_amt  = (discount / 100) * base_amount
            final_amount  = base_amount - discount_amt

            col1, col2, col3 = st.columns(3)
            col1.metric("Discount",     f"₹{discount_amt:.2f}")
            col2.metric("Final Amount", f"₹{final_amount:.2f}")
            col3.metric("Discount %",   f"{discount}%")

            if st.button("✅ Mark as Completed"):
                try:
                    with engine.begin() as conn:
                        conn.execute(
                            text("UPDATE sales_orders SET total_amount=:final, status='completed' WHERE id=:id"),
                            {"final": final_amount, "id": selected_order}
                        )
                    st.session_state["success_msg"] = f"✅ Order {selected_order} marked as completed."
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.success("✅ This order is already completed.")
    else:
        st.info("🔒 Order completion is restricted to Admin and Manager roles.")
