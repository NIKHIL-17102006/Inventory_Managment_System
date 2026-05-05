import streamlit as st
import pandas as pd
from sqlalchemy import text
from db import get_engine


# ── ID Generator ─────────────────────────────────────────────────────────────
def generate_customer_id(engine):
    query = text("SELECT id FROM customers ORDER BY id DESC LIMIT 1")
    with engine.connect() as conn:
        result = conn.execute(query).fetchone()
    if result is None:
        return "CUST0001"
    last_id = result[0]
    number = int(last_id.replace("CUST", ""))
    return f"CUST{number + 1:04d}"


# ── Main Page ─────────────────────────────────────────────────────────────────
def show_customers(role):
    st.title("👥 Customer Management")
    engine = get_engine()

    # Flash messages
    if "success_msg" in st.session_state:
        st.success(st.session_state.pop("success_msg"))
    if "error_msg" in st.session_state:
        st.error(st.session_state.pop("error_msg"))

    # ── Search & View ─────────────────────────────────────────────────────────
    st.subheader("🔍 Search Customers")
    search = st.text_input("Search by Name or Email", placeholder="Type to filter...")

    if search:
        query = text("SELECT * FROM customers WHERE name LIKE :s OR email LIKE :s")
        df = pd.read_sql(query, engine, params={"s": f"%{search.strip()}%"})
    else:
        df = pd.read_sql("SELECT * FROM customers", engine)

    st.subheader(f"📋 Customer List ({len(df)} records)")
    st.dataframe(df, use_container_width=True)

    st.markdown("---")

    # ── Add Customer (admin & manager) ────────────────────────────────────────
    if role in ("admin", "manager"):
        with st.expander("➕ Add New Customer", expanded=False):
            with st.form("add_customer_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    name  = st.text_input("Full Name *")
                    email = st.text_input("Email *")
                with col2:
                    phone   = st.text_input("Phone")
                    address = st.text_area("Address")

                if st.form_submit_button("✅ Add Customer", use_container_width=True):
                    if not name.strip() or not email.strip():
                        st.error("Name and Email are required.")
                    else:
                        try:
                            new_id = generate_customer_id(engine)
                            with engine.begin() as conn:
                                conn.execute(
                                    text("INSERT INTO customers(id,name,email,phone,address) "
                                         "VALUES(:id,:name,:email,:phone,:address)"),
                                    {"id": new_id, "name": name.strip(),
                                     "email": email.strip(), "phone": phone.strip(),
                                     "address": address.strip()}
                                )
                            st.session_state["success_msg"] = f"✅ Customer {new_id} added successfully!"
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {e}")

    # ── Edit Customer (admin & manager) ───────────────────────────────────────
    if role in ("admin", "manager") and not df.empty:
        with st.expander("✏️ Edit Customer", expanded=False):
            customer_ids = df["id"].tolist()
            selected_id  = st.selectbox("Select Customer to Edit", customer_ids, key="edit_cust_select")
            selected_row = df[df["id"] == selected_id].iloc[0]

            with st.form("edit_customer_form"):
                col1, col2 = st.columns(2)
                with col1:
                    new_name  = st.text_input("Name",    value=selected_row.get("name", ""))
                    new_email = st.text_input("Email",   value=selected_row.get("email", ""))
                with col2:
                    new_phone   = st.text_input("Phone",   value=selected_row.get("phone", "") or "")
                    new_address = st.text_area("Address", value=selected_row.get("address", "") or "")

                if st.form_submit_button("💾 Save Changes", use_container_width=True):
                    if not new_name.strip() or not new_email.strip():
                        st.error("Name and Email are required.")
                    else:
                        try:
                            with engine.begin() as conn:
                                conn.execute(
                                    text("UPDATE customers SET name=:name, email=:email, "
                                         "phone=:phone, address=:address WHERE id=:id"),
                                    {"name": new_name.strip(), "email": new_email.strip(),
                                     "phone": new_phone.strip(), "address": new_address.strip(),
                                     "id": selected_id}
                                )
                            st.session_state["success_msg"] = f"✅ Customer {selected_id} updated!"
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {e}")

    # ── Delete Customer (admin only) ──────────────────────────────────────────
    if role == "admin" and not df.empty:
        with st.expander("🗑️ Delete Customer", expanded=False):
            del_id = st.selectbox("Select Customer to Delete", df["id"].tolist(), key="del_cust_select")
            st.warning(f"⚠️ This will permanently delete customer **{del_id}**.")
            if st.button("🗑️ Confirm Delete", key="del_cust_btn"):
                try:
                    with engine.begin() as conn:
                        conn.execute(text("DELETE FROM customers WHERE id=:id"), {"id": del_id})
                    st.session_state["success_msg"] = f"✅ Customer {del_id} deleted."
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")
