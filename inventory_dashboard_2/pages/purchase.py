import streamlit as st
import pandas as pd
from sqlalchemy import text
from db import get_engine


def generate_purchase_order_id(engine):
    with engine.connect() as conn:
        result = conn.execute(text("SELECT id FROM purchase_orders ORDER BY id DESC LIMIT 1")).fetchone()
    if result is None:
        return "PO001"
    return f"PO{int(result[0].replace('PO', '')) + 1:03d}"


def generate_purchase_order_item_id(engine):
    with engine.connect() as conn:
        result = conn.execute(text("SELECT id FROM purchase_order_items ORDER BY id DESC LIMIT 1")).fetchone()
    if result is None:
        return "POI0001"
    return f"POI{int(result[0].replace('POI', '')) + 1:04d}"


def receive_stock(engine, order_item_id: str, received_qty: int):
    """Update purchase_order_items and add to inventory."""
    with engine.begin() as conn:
        row = conn.execute(
            text("SELECT variant_id, quantity_received FROM purchase_order_items WHERE id = :id"),
            {"id": order_item_id}
        ).fetchone()
        if not row:
            return "❌ Order item not found."
        variant_id, current_received = row
        new_received = current_received + received_qty

        conn.execute(
            text("UPDATE purchase_order_items SET quantity_received=:qty WHERE id=:id"),
            {"qty": new_received, "id": order_item_id}
        )
        conn.execute(
            text("UPDATE inventory SET quantity = quantity + :qty WHERE variant_id = :vid"),
            {"qty": received_qty, "vid": variant_id}
        )
    return f"✅ Stock received successfully. New received total: {new_received}"


def show_purchase(role):
    st.title("🚚 Purchase Orders")
    engine = get_engine()

    if "success_msg" in st.session_state:
        st.success(st.session_state.pop("success_msg"))
    if "error_msg" in st.session_state:
        st.error(st.session_state.pop("error_msg"))

    # ── Create Purchase Order ─────────────────────────────────────────────────
    st.subheader("📝 Create Purchase Order")

    suppliers = pd.read_sql("SELECT id, name FROM suppliers ORDER BY name", engine)
    if suppliers.empty:
        st.warning("No suppliers found.")
        return
    suppliers["label"]     = suppliers["name"] + " (" + suppliers["id"] + ")"
    selected_supplier      = st.selectbox("🏭 Select Supplier", suppliers["label"])
    supplier_id            = suppliers[suppliers["label"] == selected_supplier]["id"].values[0]

    product_query = """
        SELECT
            i.id    AS inventory_id,
            v.id    AS variant_id,
            p.name  AS product_name,
            i.quantity
        FROM inventory i
        JOIN product_variants v ON i.variant_id = v.id
        JOIN products p         ON v.product_id  = p.id
        ORDER BY p.name
    """
    df              = pd.read_sql(product_query, engine)
    df["label"]     = df["product_name"] + " (" + df["inventory_id"] + ")"
    selected_prod   = st.selectbox("📦 Select Product", df["label"])
    row             = df[df["label"] == selected_prod].iloc[0]
    variant_id      = row["variant_id"]

    col1, col2 = st.columns(2)
    with col1:
        qty       = st.number_input("Quantity", min_value=1, step=1)
    with col2:
        unit_cost = st.number_input("Unit Cost (₹)", min_value=0.01, step=100.0, format="%.2f")

    total_amount = qty * unit_cost
    st.markdown(f"### 💰 Total Amount: ₹{total_amount:,.2f}")

    if st.button("📦 Create Purchase Order"):
        try:
            po_id  = generate_purchase_order_id(engine)
            poi_id = generate_purchase_order_item_id(engine)
            with engine.begin() as conn:
                conn.execute(
                    text("INSERT INTO purchase_orders(id,supplier_id,created_by,status,total_amount) "
                         "VALUES(:id,:sid,:emp,'pending',:total)"),
                    {"id": po_id, "sid": supplier_id,
                     "emp": st.session_state.user["id"], "total": total_amount}
                )
                conn.execute(
                    text("INSERT INTO purchase_order_items(id,order_id,variant_id,quantity_ordered,"
                         "quantity_received,unit_cost) VALUES(:iid,:oid,:vid,:qty,0,:cost)"),
                    {"iid": poi_id, "oid": po_id, "vid": variant_id,
                     "qty": qty, "cost": unit_cost}
                )
            st.session_state["success_msg"] = f"✅ Purchase Order **{po_id}** created! Item ID: {poi_id}"
            st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")

    st.markdown("---")

    # ── Receive Goods ─────────────────────────────────────────────────────────
    st.subheader("📥 Receive Goods")

    # Show pending purchase order items for easy reference
    pending_df = pd.read_sql("""
        SELECT
            poi.id          AS Item_ID,
            po.id           AS Order_ID,
            p.name          AS Product,
            poi.quantity_ordered   AS Ordered,
            poi.quantity_received  AS Received,
            po.status
        FROM purchase_order_items poi
        JOIN purchase_orders po ON poi.order_id = po.id
        JOIN product_variants v ON poi.variant_id = v.id
        JOIN products p         ON v.product_id   = p.id
        WHERE po.status = 'pending'
        ORDER BY po.id DESC
    """, engine)

    if not pending_df.empty:
        st.dataframe(pending_df, use_container_width=True)
    else:
        st.info("No pending purchase orders.")

    col1, col2 = st.columns(2)
    with col1:
        order_item_id = st.text_input("Order Item ID (e.g. POI0001)")
    with col2:
        recv_qty = st.number_input("Received Quantity", min_value=1, step=1)

    if st.button("✅ Receive Goods"):
        if not order_item_id.strip():
            st.error("Please enter an Order Item ID.")
        else:
            msg = receive_stock(engine, order_item_id.strip(), int(recv_qty))
            if msg.startswith("✅"):
                st.session_state["success_msg"] = msg
                st.rerun()
            else:
                st.error(msg)
