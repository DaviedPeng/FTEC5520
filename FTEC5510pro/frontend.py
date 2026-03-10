"""
Streamlit Frontend Application - Privacy-Compliant Trading System
Provides a user interface for user registration, KYC, transactions, and regulatory audits.
"""

import streamlit as st
import requests
import json
from datetime import datetime
from typing import Optional

# API Base URL
API_BASE_URL = "http://localhost:8000/api/v1"

# Page Configuration
st.set_page_config(
    page_title="Privacy-Compliant Trading System",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'access_token' not in st.session_state:
    st.session_state.access_token = None
if 'current_user' not in st.session_state:
    st.session_state.current_user = None


def get_headers() -> dict:
    """Get API request headers"""
    headers = {"Content-Type": "application/json"}
    if st.session_state.access_token:
        headers["Authorization"] = f"Bearer {st.session_state.access_token}"
    return headers


def make_request(method: str, endpoint: str, data: Optional[dict] = None) -> dict:
    """Send API request"""
    url = f"{API_BASE_URL}{endpoint}"
    headers = get_headers()

    try:
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            response = requests.post(url, json=data, headers=headers)
        else:
            return {"error": f"Unsupported request method: {method}"}

        # Check response status
        if response.status_code == 422:
            # 422 error is usually a validation error, try to get detailed error information
            try:
                error_detail = response.json()
                detail_msg = error_detail.get("detail", [])
                if isinstance(detail_msg, list):
                    # Extract validation error information
                    errors = []
                    for item in detail_msg:
                        if isinstance(item, dict):
                            loc = " -> ".join(str(x) for x in item.get("loc", []))
                            msg = item.get("msg", "")
                            errors.append(f"{loc}: {msg}")
                        else:
                            errors.append(str(item))
                    error_msg = "; ".join(errors) if errors else "Validation failed"
                else:
                    error_msg = str(detail_msg)
                return {"error": f"Validation Error: {error_msg}"}
            except:
                return {"error": f"Validation Error: {response.text}"}

        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        # Handle HTTP errors
        try:
            error_detail = e.response.json()
            detail_msg = error_detail.get("detail", str(e))
            return {"error": detail_msg}
        except:
            return {"error": str(e)}
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}


def login_page():
    """Login Page"""
    st.title("🔒 Privacy-Compliant Trading System")
    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.subheader("User Login")

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login", use_container_width=True)

            if submit:
                if not username or not password:
                    st.error("Please enter username and password")
                else:
                    result = make_request("POST", "/users/login", {
                        "username": username,
                        "password": password
                    })

                    if "error" in result:
                        st.error(f"Login failed: {result['error']}")
                    else:
                        st.session_state.access_token = result.get("access_token")
                        st.session_state.current_user = result.get("user")
                        st.success("Login successful!")
                        st.rerun()

        st.markdown("---")
        st.markdown("### Don't have an account yet?")
        if st.button("Go to Register", use_container_width=True):
            st.session_state.page = "register"
            st.rerun()


def register_page():
    """Registration Page"""
    st.title("📝 User Registration")
    st.markdown("---")

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        with st.form("register_form"):
            username = st.text_input("Username", help="Please enter a username (3-50 characters)")
            email = st.text_input("Email", help="Please enter a valid email address, e.g., user@example.com")
            password = st.text_input("Password", type="password", help="Password length 6-72 characters, a strong password is recommended")
            confirm_password = st.text_input("Confirm Password", type="password")
            submit = st.form_submit_button("Register", use_container_width=True)

            if submit:
                # Frontend validation
                validation_errors = []

                if not all([username, email, password, confirm_password]):
                    validation_errors.append("Please fill in all fields")
                elif len(username) < 3 or len(username) > 50:
                    validation_errors.append("Username length must be between 3 and 50 characters")
                elif "@" not in email or "." not in email.split("@")[-1]:
                    validation_errors.append("Please enter a valid email address")
                elif len(password) < 6:
                    validation_errors.append("Password must be at least 6 characters long")
                else:
                    # Check password byte length
                    password_bytes_len = len(password.encode('utf-8'))
                    if password_bytes_len > 72:
                        validation_errors.append(f"Password length cannot exceed 72 bytes (current: {password_bytes_len} bytes)")
                    elif password != confirm_password:
                        validation_errors.append("The two passwords entered do not match")

                # If there are validation errors, display the error messages
                if validation_errors:
                    for error in validation_errors:
                        st.error(error)
                else:
                    # All validations passed, continue with the registration process
                    with st.spinner("Registering..."):
                        result = make_request("POST", "/users/register", {
                            "username": username.strip(),
                            "email": email.strip().lower(),
                            "password": password
                        })

                        if "error" in result:
                            error_msg = result['error']
                            st.error(f"Registration failed: {error_msg}")
                            # Display detailed error information (if any)
                            if "Validation Error" in error_msg:
                                st.info("Hint: Please check if the email format is correct (e.g., user@example.com)")
                            elif "72字节" in error_msg or "72 bytes" in error_msg or "cannot be longer" in error_msg:
                                st.warning("⚠️ Password length exceeds limit")
                                st.info("💡 Hint: The password cannot be longer than 72 bytes (about 72 characters). Please use a shorter password.")
                            elif "500" in error_msg or "Internal Server Error" in error_msg:
                                st.warning("⚠️ Internal Server Error, please check the backend logs for details")
                                st.info("💡 Hint: It might be a database connection issue. Please ensure the backend service is running correctly.")
                        else:
                            st.success("Registration successful! Please log in")
                            st.session_state.page = "login"
                            st.rerun()

        st.markdown("---")
        if st.button("Back to Login", use_container_width=True, key="return_login"):
            st.session_state.page = "login"
            st.experimental_rerun()


def kyc_page():
    """KYC Submission Page"""
    st.title("📋 KYC Verification")
    st.markdown("---")

    if not st.session_state.current_user:
        st.error("Please log in first")
        return

    user_info = st.session_state.current_user

    # Display current user information (for debugging)
    with st.expander("📋 Current User Information", expanded=False):
        st.json(user_info)

    if user_info.get("kyc_status") == "verified":
        st.success("✅ You have completed KYC verification")
        st.info("Your KYC Status: Verified")
        return

    with st.form("kyc_form"):
        st.subheader("Submit KYC Information")
        full_name = st.text_input("Full Name")
        id_number = st.text_input("ID Number")
        country = st.selectbox("Country/Region", ["HK", "CN", "US", "UK", "SG"])
        risk_level = st.selectbox("Risk Level", ["low", "medium", "high"])
        kyc_level = st.selectbox("KYC Level", ["standard", "enhanced"])

        submit = st.form_submit_button("Submit KYC", use_container_width=True)

        if submit:
            if not all([full_name, id_number, country]):
                st.error("Please fill in all required fields")
            else:
                with st.spinner("Processing KYC information..."):
                    result = make_request("POST", "/users/kyc", {
                        "full_name": full_name,
                        "id_number": id_number,
                        "country": country,
                        "risk_level": risk_level,
                        "kyc_level": kyc_level
                    })

                    if "error" in result:
                        st.error(f"KYC submission failed: {result['error']}")
                    else:
                        st.success("✅ KYC submitted successfully!")
                        st.session_state.current_user["kyc_status"] = "verified"
                        st.rerun()


def transaction_page():
    """Transaction Page"""
    st.title("💰 Create Transaction")
    st.markdown("---")

    if not st.session_state.current_user:
        st.error("Please log in first")
        return

    user_info = st.session_state.current_user
    if user_info.get("kyc_status") != "verified":
        st.warning("⚠️ Please complete KYC verification before making transactions")
        if st.button("Go to KYC Verification", key="go_to_kyc"):
            st.session_state.page = "kyc"
            st.experimental_rerun()
        return

    with st.form("transaction_form"):
        st.subheader("Create a privacy-preserving transaction")
        amount = st.number_input("Transaction Amount", min_value=0.01, value=1000.0, step=0.01)
        currency = st.selectbox("Currency", ["HKD", "USD", "CNY"])
        recipient = st.text_input("Recipient Identifier")
        transaction_type = st.selectbox("Transaction Type", ["transfer", "exchange", "cross_border"])

        submit = st.form_submit_button("Create Transaction", use_container_width=True)

        if submit:
            if not recipient:
                st.error("Please enter the recipient identifier")
            else:
                with st.spinner("Generating ZK proof and creating transaction..."):
                    result = make_request("POST", "/transactions/create", {
                        "amount": amount,
                        "currency": currency,
                        "recipient": recipient,
                        "transaction_type": transaction_type
                    })

                    if "error" in result:
                        st.error(f"Transaction creation failed: {result['error']}")
                    else:
                        st.success("✅ Transaction created successfully!")
                        st.json(result)


def transaction_history_page():
    """Transaction History Page"""
    st.title("📊 Transaction History")
    st.markdown("---")

    if not st.session_state.current_user:
        st.error("Please log in first")
        return

    col1, col2 = st.columns([3, 1])

    with col2:
        page = st.number_input("Page", min_value=1, value=1)
        limit = st.selectbox("Items per page", [10, 20, 50], index=1)

    with st.spinner("Loading transaction history..."):
        result = make_request("GET", f"/transactions/user/history?page={page}&limit={limit}")

        if "error" in result:
            st.error(f"Failed to load: {result['error']}")
        else:
            transactions = result.get("transactions", [])
            pagination = result.get("pagination", {})

            if transactions:
                st.subheader(f"Total of {pagination.get('total', 0)} transactions")

                for tx in transactions:
                    with st.expander(f"Transaction Hash: {tx.get('transaction_hash', 'N/A')[:16]}... | Amount: {tx.get('amount', 0)} {tx.get('currency', 'HKD')} | {tx.get('timestamp', 'N/A')}"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Transaction Type**: {tx.get('type', 'N/A')}")
                            st.write(f"**Status**: {tx.get('status', 'N/A')}")
                            st.write(f"**Timestamp**: {tx.get('timestamp', 'N/A')}")
                        with col2:
                            st.write(f"**Amount**: {tx.get('amount', 0)} {tx.get('currency', 'HKD')}")
                            st.write(f"**Transaction Hash**: {tx.get('transaction_hash', 'N/A')}")
                            st.json(tx.get('public_output', {}))
            else:
                st.info("No transaction records yet")


# frontend.py

def audit_page():
    """Regulatory Audit Page (with status lock to prevent loop submission)"""
    st.title("🔍 Regulatory Audit")
    st.markdown("---")

    # --- State Management ---
    # Initialize session_state to track form submission status and audit results
    if 'audit_form_submitted' not in st.session_state:
        st.session_state.audit_form_submitted = False
    if 'audit_result' not in st.session_state:
        st.session_state.audit_result = None

    # If the form has not been successfully submitted, display the form
    if not st.session_state.audit_form_submitted:
        st.subheader("Transaction Audit Access")
        with st.form("audit_form"):
            regulator_id = st.text_input("Regulator ID", value="regulator_001", help="Must start with 'regulator_'")
            transaction_hash = st.text_input("Transaction Hash")
            reason = st.text_area("Reason for Access")

            submit = st.form_submit_button("Request Audit Access", use_container_width=True)

            if submit:
                if not all([regulator_id, transaction_hash, reason]):
                    st.error("Please fill in all fields")
                elif not regulator_id.startswith("regulator_"):
                    st.error("Regulator ID must start with 'regulator_'")
                else:
                    with st.spinner("Processing audit request..."):
                        result = make_request("POST", "/audit/access", {
                            "regulator_id": regulator_id,
                            "transaction_hash": transaction_hash,
                            "reason": reason
                        })

                        if "error" in result:
                            st.error(f"Audit access request failed: {result['error']}")
                        else:
                            st.success("✅ Audit access request processed successfully!")
                            # Key: Set a status lock to indicate that the form has been successfully submitted
                            st.session_state.audit_form_submitted = True

                            # If access is granted, store the result in session_state
                            if result.get("access_granted"):
                                st.session_state.audit_result = {
                                    "encrypted_data": result.get("transaction_data"),
                                    "regulator_id": regulator_id,
                                    "api_response": result
                                }

                            # Force a page refresh to enter the 'submitted' state
                            st.rerun()

    # If the form has already been successfully submitted, display the results and next steps
    else:
        st.success("✅ Audit access request has been successfully submitted.")

        # Display the full API response
        if st.session_state.audit_result and st.session_state.audit_result.get("api_response"):
            with st.expander("View API Response Details"):
                st.json(st.session_state.audit_result["api_response"])

        # --- Decryption Part (Completely Independent) ---
        if st.session_state.audit_result and st.session_state.audit_result.get("encrypted_data"):
            st.markdown("---")
            st.subheader("Data Decryption")

            encrypted_data = st.session_state.audit_result["encrypted_data"]
            regulator_id = st.session_state.audit_result["regulator_id"]

            st.info(f"Encrypted data has been obtained, preparing to decrypt for regulator **{regulator_id}**.")

            if st.button("Decrypt Data", use_container_width=True, key="decrypt_audit_data"):
                with st.spinner("Decrypting..."):
                    decrypt_result = make_request(
                        "GET",
                        f"/audit/decrypt?encrypted_data={encrypted_data}&regulator_id={regulator_id}"
                    )

                    if "error" in decrypt_result:
                        st.error(f"Decryption failed: {decrypt_result['error']}")
                    else:
                        st.success("Decryption successful!")
                        st.json(decrypt_result.get("data", {}))

        st.markdown("---")
        # Provide a button to reset the state for the next audit
        if st.button("Start a New Audit Request", use_container_width=True):
            st.session_state.audit_form_submitted = False
            st.session_state.audit_result = None
            st.rerun()

def main():
    """Main function"""
    # Initialize session state
    if 'access_token' not in st.session_state:
        st.session_state.access_token = None
    if 'current_user' not in st.session_state:
        st.session_state.current_user = None
    if 'page' not in st.session_state:
        st.session_state.page = "login"  # Default page

    # Sidebar Navigation
    with st.sidebar:
        st.title("🔒 Privacy-Compliant Trading System")
        st.markdown("---")

        if st.session_state.current_user:
            st.success(f"Logged in as: {st.session_state.current_user.get('username', 'N/A')}")
            st.markdown("---")

            # Use st.session_state to directly update the page status, avoiding rerun
            if st.button("📋 KYC Verification", use_container_width=True, key="nav_kyc"):
                st.session_state.page = "kyc"

            if st.button("💰 Create Transaction", use_container_width=True, key="nav_transaction"):
                st.session_state.page = "transaction"

            if st.button("📊 Transaction History", use_container_width=True, key="nav_history"):
                st.session_state.page = "history"

            if st.button("🔍 Regulatory Audit", use_container_width=True, key="nav_audit"):
                st.session_state.page = "audit"

            st.markdown("---")
            if st.button("🚪 Logout", use_container_width=True, key="nav_logout"):
                st.session_state.access_token = None
                st.session_state.current_user = None
                st.session_state.page = "login"
        else:
            if st.button("🔑 Login", use_container_width=True, key="sidebar_login"):
                st.session_state.page = "login"

            if st.button("📝 Register", use_container_width=True, key="sidebar_register"):
                st.session_state.page = "register"

    # Page Routing - simplified logic to avoid recursion
    # Ensure that non-logged-in users can only access the login and registration pages
    if not st.session_state.current_user and st.session_state.page not in ["login", "register"]:
        st.session_state.page = "login"

    # Page Display
    if st.session_state.page == "register":
        register_page()
    elif st.session_state.page == "login":
        login_page()
    elif st.session_state.page == "kyc":
        kyc_page()
    elif st.session_state.page == "transaction":
        transaction_page()
    elif st.session_state.page == "history":
        transaction_history_page()
    elif st.session_state.page == "audit":
        audit_page()
    else:
        # Default page
        if st.session_state.current_user:
            # Logged-in users will see their profile by default
            st.title("👤 User Information")
            st.markdown("---")
            st.json(st.session_state.current_user)
        else:
            # Non-logged-in users will see the login page by default
            login_page()


if __name__ == "__main__":
    main()