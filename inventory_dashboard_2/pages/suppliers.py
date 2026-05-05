import streamlit as st
import pandas as pd
from sqlalchemy import text
from db import get_engine


def generate_supplier_id(engine):
    with engine.connect() as conn:
        result = conn.execute(text("SELECT id FROM suppliers ORDER BY id DESC LIMIT 1")).fetchone()
    if result is None:
        return "SUP0001"
    return f"SUP{int(result[0].replace('SUP', '')) + 1:04d}"


def show_suppliers(role):
    st.title("🏭 Supplier Management")
    engine = get_engine()

    if "success_msg" in st.session_state:
        st.success(st.session_state.pop("success_msg"))
    if "error_msg" in st.session_state:
        st.error(st.session_state.pop("error_msg"))

    # ── View Suppliers ────────────────────────────────────────────────────────
    df = pd.read_sql("SELECT * FROM suppliers ORDER BY name", engine)
    st.subheader(f"📋 Supplier List ({len(df)} suppliers)")
    st.dataframe(df, use_container_width=True)

    st.markdown("---")

    # ── Add Supplier (admin & manager) ────────────────────────────────────────
    if role in ("admin", "manager"):
        with st.expander("➕ Add New Supplier", expanded=False):
            with st.form("add_supplier_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    name  = st.text_input("Supplier Name *")
                    email = st.text_input("Email")
                with col2:
                    phone   = st.text_input("Phone")
                    address = st.text_area("Address")

                if st.form_submit_button("✅ Add Supplier", use_container_width=True):
                    if not name.strip():
                        st.error("Supplier name is required.")
                    else:
                        try:
                            supplier_id = generate_supplier_id(engine)
                            with engine.begin() as conn:
                                conn.execute(
                                    text("INSERT INTO suppliers(id,name,email,phone,address) "
                                         "VALUES(:id,:name,:email,:phone,:address)"),
                                    {"id": supplier_id, "name": name.strip(),
                                     "email": email.strip(), "phone": phone.strip(),
                                     "address": address.strip()}
                                )
                            st.session_state["success_msg"] = f"✅ Supplier {supplier_id} added!"
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {e}")

    # ── Edit Supplier (admin & manager) ───────────────────────────────────────
    if role in ("admin", "manager") and not df.empty:
        with st.expander("✏️ Edit Supplier", expanded=False):
            selected_id  = st.selectbox("Select Supplier", df["id"].tolist(), key="edit_sup_select")
            selected_row = df[df["id"] == selected_id].iloc[0]

            with st.form("edit_supplier_form"):
                col1, col2 = st.columns(2)
                with col1:
                    new_name  = st.text_input("Name",  value=selected_row.get("name", ""))
                    new_email = st.text_input("Email", value=selected_row.get("email", "") or "")
                with col2:
                    new_phone   = st.text_input("Phone",   value=selected_row.get("phone", "") or "")
                    new_address = st.text_area("Address",  value=selected_row.get("address", "") or "")

                if st.form_submit_button("💾 Save Changes", use_container_width=True):
                    if not new_name.strip():
                        st.error("Name is required.")
                    else:
                        try:
                            with engine.begin() as conn:
                                conn.execute(
                                    text("UPDATE suppliers SET name=:name, email=:email, "
                                         "phone=:phone, address=:address WHERE id=:id"),
                                    {"name": new_name.strip(), "email": new_email.strip(),
                                     "phone": new_phone.strip(), "address": new_address.strip(),
                                     "id": selected_id}
                                )
                            st.session_state["success_msg"] = f"✅ Supplier {selected_id} updated!"
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {e}")

    # ── Delete Supplier (admin only) ──────────────────────────────────────────
    if role == "admin" and not df.empty:
        with st.expander("🗑️ Delete Supplier", expanded=False):
            del_id = st.selectbox("Select Supplier to Delete", df["id"].tolist(), key="del_sup_select")
            st.warning(f"⚠️ This will permanently delete supplier **{del_id}**.")
            if st.button("🗑️ Confirm Delete", key="del_sup_btn"):
                try:
                    with engine.begin() as conn:
                        conn.execute(text("DELETE FROM suppliers WHERE id=:id"), {"id": del_id})
                    st.session_state["success_msg"] = f"✅ Supplier {del_id} deleted."
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {e}")
