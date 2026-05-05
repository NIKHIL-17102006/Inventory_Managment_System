import streamlit as st
import pandas as pd
from sqlalchemy import text
from db import get_engine


def generate_order_id(engine):
    with engine.connect() as conn:
        result = conn.execute(text("SELECT id FROM sales_orders ORDER BY id DESC LIMIT 1")).fetchone()
    if result is None:
        return "SO0001"
    return f"SO{int(result[0].replace('SO', '')) + 1:04d}"


def generate_item_id(engine):
    with engine.connect() as conn:
        result = conn.execute(text("SELECT id FROM sales_order_items ORDER BY id DESC LIMIT 1")).fetchone()
    if result is None:
        return "SOI00001"
    return f"SOI{int(result[0].replace('SOI', '')) + 1:05d}"


def show_sales(role):
    st.title("🛒 Create Sales Order")
    engine = get_engine()

    if "success_msg" in st.session_state:
        st.success(st.session_state.pop("success_msg"))
    if "error_msg" in st.session_state:
        st.error(st.session_state.pop("error_msg"))

    # ── Select Customer ───────────────────────────────────────────────────────
    customers = pd.read_sql("SELECT id, name FROM customers ORDER BY name", engine)
    if customers.empty:
        st.warning("No customers found. Please add a customer first.")
        return
    customers["label"] = customers["name"] + " (" + customers["id"].astype(str) + ")"
    selected_customer  = st.selectbox("👤 Select Customer", customers["label"])
    customer_id        = customers[customers["label"] == selected_customer]["id"].values[0]

    # ── Select Product ────────────────────────────────────────────────────────
    product_query = """
        SELECT
            i.id   AS Inventory_Id,
            v.id   AS Variant_Id,
            p.name AS Product_Name,
            i.quantity AS Quantity,
            (p.base_price + v.price_modifier) AS price
        FROM inventory i
        JOIN product_variants v ON i.variant_id = v.id
        JOIN products p         ON v.product_id  = p.id
        WHERE i.quantity > 0
        ORDER BY p.name
    """
    df = pd.read_sql(product_query, engine)
    if df.empty:
        st.warning("No products in stock.")
        return
    df["label"]       = df["Product_Name"] + " (" + df["Inventory_Id"].astype(str) + ")"
    selected_product  = st.selectbox("📦 Select Product", df["label"])
    selected_row      = df[df["label"] == selected_product].iloc[0]

    available_qty = int(selected_row["Quantity"])
    unit_price    = float(selected_row["price"])
    st.info(f"Available Stock: **{available_qty}** units | Unit Price: **₹{unit_price:.2f}**")

    # ── Quantity & Order Preview ──────────────────────────────────────────────
    qty = st.number_input("Enter Quantity", min_value=1, max_value=available_qty, step=1)
    total_amount = qty * unit_price
    st.markdown(f"### 💰 Order Total: ₹{total_amount:.2f}")

    # ── Create Order ──────────────────────────────────────────────────────────
    if st.button("🛒 Create Order"):
        try:
            order_id   = generate_order_id(engine)
            item_id    = generate_item_id(engine)
            variant_id = selected_row["Variant_Id"]
            inv_id     = selected_row["Inventory_Id"]

            with engine.begin() as conn:
                conn.execute(
                    text("INSERT INTO sales_orders(id,customer_id,created_by,total_amount,status) "
                         "VALUES(:id,:cust,:emp,:total,'processing')"),
                    {"id": order_id, "cust": customer_id,
                     "emp": st.session_state.user["id"], "total": total_amount}
                )
                conn.execute(
                    text("INSERT INTO sales_order_items(id,order_id,variant_id,quantity,unit_price) "
                         "VALUES(:iid,:oid,:vid,:qty,:price)"),
                    {"iid": item_id, "oid": order_id,
                     "vid": variant_id, "qty": qty, "price": unit_price}
                )
                conn.execute(
                    text("UPDATE inventory SET quantity = quantity - :qty WHERE id = :id"),
                    {"qty": qty, "id": inv_id}
                )

            st.session_state["success_msg"] = (
                f"✅ Order **{order_id}** created | Total: ₹{total_amount:.2f}"
            )
            st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")
