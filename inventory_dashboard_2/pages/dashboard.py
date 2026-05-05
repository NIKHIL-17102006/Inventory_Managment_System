import streamlit as st
import pandas as pd
from db import get_engine


def show_dashboard(role):
    st.title("🏠 Analytics Dashboard")
    engine = get_engine()

    # ── KPI Metrics ──────────────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)

    total_products = pd.read_sql("SELECT COUNT(*) AS c FROM products", engine).iloc[0]["c"]
    total_customers = pd.read_sql("SELECT COUNT(*) AS c FROM customers", engine).iloc[0]["c"]
    total_orders = pd.read_sql("SELECT COUNT(*) AS c FROM sales_orders", engine).iloc[0]["c"]
    total_revenue = pd.read_sql(
        "SELECT COALESCE(SUM(total_amount),0) AS r FROM sales_orders WHERE status='completed'", engine
    ).iloc[0]["r"]
    low_stock = pd.read_sql(
        "SELECT COUNT(*) AS c FROM inventory WHERE quantity < low_stock_threshold", engine
    ).iloc[0]["c"]

    col1.metric("🛍️ Total Products", int(total_products))
    col2.metric("👥 Customers", int(total_customers))
    col3.metric("📋 Orders", int(total_orders))
    col4.metric("💰 Revenue", f"₹{float(total_revenue):,.2f}")

    st.markdown("---")

    # ── Row 2: Sales Trend + Order Status ────────────────────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("📈 Sales Trend (Last 30 Days)")
        sales_df = pd.read_sql("""
            SELECT DATE(order_date) AS date, SUM(total_amount) AS revenue
            FROM sales_orders
            WHERE order_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            GROUP BY DATE(order_date)
            ORDER BY date
        """, engine)
        if not sales_df.empty:
            sales_df["date"] = pd.to_datetime(sales_df["date"])
            st.line_chart(sales_df.set_index("date")["revenue"])
        else:
            st.info("No sales data in the last 30 days.")

    with col_right:
        st.subheader("🥧 Order Status Breakdown")
        status_df = pd.read_sql("""
            SELECT status, COUNT(*) AS count
            FROM sales_orders
            GROUP BY status
        """, engine)
        if not status_df.empty:
            st.bar_chart(status_df.set_index("status")["count"])
        else:
            st.info("No orders found.")

    st.markdown("---")

    # ── Row 3: Top Products + Low Stock Alert ────────────────────────────────
    col_left2, col_right2 = st.columns(2)

    with col_left2:
        st.subheader("🏆 Top 5 Selling Products")
        top_products = pd.read_sql("""
            SELECT p.name AS Product, SUM(soi.quantity) AS Units_Sold
            FROM sales_order_items soi
            JOIN product_variants v ON soi.variant_id = v.id
            JOIN products p ON v.product_id = p.id
            GROUP BY p.name
            ORDER BY Units_Sold DESC
            LIMIT 5
        """, engine)
        if not top_products.empty:
            st.bar_chart(top_products.set_index("Product")["Units_Sold"])
        else:
            st.info("No sales data yet.")

    with col_right2:
        st.subheader(f"⚠️ Low Stock Alerts ({int(low_stock)} items)")
        low_stock_df = pd.read_sql("""
            SELECT p.name AS Product, i.quantity AS Stock, i.low_stock_threshold AS Threshold
            FROM inventory i
            JOIN product_variants v ON i.variant_id = v.id
            JOIN products p ON v.product_id = p.id
            WHERE i.quantity < i.low_stock_threshold
            ORDER BY i.quantity ASC
            LIMIT 10
        """, engine)
        if not low_stock_df.empty:
            st.dataframe(
                low_stock_df.style.applymap(
                    lambda v: "background-color:#ffe0e0; color:#c0392b; font-weight:700"
                    if isinstance(v, (int, float)) and v == 0 else "",
                    subset=["Stock"]
                ),
                use_container_width=True
            )
        else:
            st.success("✅ All items are sufficiently stocked!")

    st.markdown("---")

    # ── Row 4: Recent Orders ─────────────────────────────────────────────────
    st.subheader("🕐 Recent Orders")
    recent_orders = pd.read_sql("""
        SELECT so.id AS Order_ID, c.name AS Customer, so.status AS Status,
               so.total_amount AS Amount, so.order_date AS Date
        FROM sales_orders so
        JOIN customers c ON so.customer_id = c.id
        ORDER BY so.order_date DESC
        LIMIT 10
    """, engine)
    if not recent_orders.empty:
        st.dataframe(recent_orders, use_container_width=True)
    else:
        st.info("No recent orders.")
