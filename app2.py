import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import datetime

# --- 1. CONFIGURATION & CONSTANTS ---
TOTAL_AVAILABLE_TIME = 455 

# Machine Data: (Cycle Time, Load/Unload Time, Image URL)
# Note: You can replace these URLs with local paths like "images/m1.jpg"
MACHINE_DEFAULTS = {
    "Machine 1": (3.25, 0.5, "https://cdn-icons-png.flaticon.com/512/2268/2268301.png"), 
    "Machine 2": (3.10, 0.5, "https://cdn-icons-png.flaticon.com/512/2268/2268301.png"),
    "Machine 3": (3.71, 0.4, "https://cdn-icons-png.flaticon.com/512/2268/2268301.png"), 
    "Machine 4": (3.20, 0.4, "https://cdn-icons-png.flaticon.com/512/2268/2268301.png"),
    "Machine 5": (4.41, 0.9, "https://cdn-icons-png.flaticon.com/512/2268/2268301.png"), 
    "Machine 6": (3.54, 0.7, "https://cdn-icons-png.flaticon.com/512/2268/2268301.png"),
    "Machine 7": (3.13, 0.6, "https://cdn-icons-png.flaticon.com/512/2268/2268301.png"), 
    "Machine 8": (3.60, 0.7, "https://cdn-icons-png.flaticon.com/512/2268/2268301.png"),
    "Machine 9": (4.50, 0.5, "https://cdn-icons-png.flaticon.com/512/2268/2268301.png"), 
    "Machine 10": (4.50, 0.5,"https://cdn-icons-png.flaticon.com/512/2268/2268301.png")
}

# --- 2. DATABASE FUNCTIONS ---
def init_db():
    conn = sqlite3.connect('shopfloor_oee.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS production_logs
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  timestamp TEXT, employee_id TEXT, shift TEXT, 
                  machine_name TEXT, actual_output INTEGER, planned_output INTEGER, 
                  idle_time INTEGER, downtime_reason TEXT, oee_score REAL)''')
    conn.commit()
    conn.close()

def save_data(data_tuple):
    conn = sqlite3.connect('shopfloor_oee.db')
    c = conn.cursor()
    c.execute('''INSERT INTO production_logs 
                 (timestamp, employee_id, shift, machine_name, actual_output, 
                  planned_output, idle_time, downtime_reason, oee_score) 
                 VALUES (?,?,?,?,?,?,?,?,?)''', data_tuple)
    conn.commit()
    conn.close()

def get_data():
    conn = sqlite3.connect('shopfloor_oee.db')
    df = pd.read_sql_query("SELECT * FROM production_logs", conn)
    conn.close()
    return df

# --- 3. APP SETUP ---
st.set_page_config(page_title="OEE Master System", layout="wide")
init_db()

st.sidebar.title("Factory Navigation")
page = st.sidebar.radio("Go to:", ["📝 Data Entry", "📊 Analytics Dashboard", "📜 History Logs"])

# --- PAGE 1: DATA ENTRY ---
if page == "📝 Data Entry":
    st.title("Machine Production Entry")
    
    with st.sidebar.expander("Session Credentials", expanded=True):
        emp_id = st.text_input("Employee ID")
        shift = st.selectbox("Shift", ["1", "2", "3"])

    if not emp_id:
        st.warning("Please enter your Employee ID in the sidebar to access the machines.")
    else:
        # Machine Selection Area
        selected_machine = st.selectbox("Select Machine to Operate", list(MACHINE_DEFAULTS.keys()))
        cycle_time, load_time, img_url = MACHINE_DEFAULTS[selected_machine]
        eff_cycle_time = cycle_time + load_time
        
        # Display Machine Info Card
        st.divider()
        info_col, img_col = st.columns([2, 1])
        with info_col:
            st.subheader(f"⚙️ Configuration: {selected_machine}")
            st.write(f"**Ideal Cycle Time:** {cycle_time} min")
            st.write(f"**Loading/Unloading:** {load_time} min")
            st.write(f"**Total Available Time:** {TOTAL_AVAILABLE_TIME} min")
            st.info(f"Effective Cycle Time (Calculated): {eff_cycle_time:.2f} min")
            
        with img_col:
            st.image(img_url, width=150, caption=f"Status: {selected_machine}")

        st.divider()
        
        # Entry Form
        input_col1, input_col2 = st.columns(2)
        with input_col1:
            actual = st.number_input("Actual Output (Units)", min_value=0, step=1, format="%d")
            planned = st.number_input("Planned Output (Units)", min_value=1, step=1, format="%d")
            idle = st.number_input("Downtime / Idle Time (Min)", min_value=0, step=1, format="%d")
            reason = st.selectbox("Downtime Reason", ["None", "Mechanical", "Tooling", "Material", "Other"])
        
        with input_col2:
            # OEE Calculation
            availability = (TOTAL_AVAILABLE_TIME - idle) / TOTAL_AVAILABLE_TIME
            operating_time = TOTAL_AVAILABLE_TIME - idle
            performance = (actual * eff_cycle_time) / operating_time if operating_time > 0 else 0
            quality = actual / planned if planned > 0 else 0
            oee = (availability * performance * quality) * 100
            
            st.metric("Shift OEE Prediction", f"{oee:.2f}%")
            
            if st.button("Submit Shift Data", use_container_width=True):
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                save_data((timestamp, emp_id, shift, selected_machine, actual, planned, idle, reason, round(oee, 2)))
                st.success(f"Data for {selected_machine} has been synchronized.")

# --- PAGE 2: DASHBOARD ---
elif page == "📊 Analytics Dashboard":
    st.title("Performance Analytics")
    df = get_data()

    if df.empty:
        st.info("Dashboard is empty. Submit data via the Entry Form first.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("OEE per Machine")
            fig = px.bar(df.groupby('machine_name')['oee_score'].mean().reset_index(), 
                         x='machine_name', y='oee_score', color='oee_score', 
                         color_continuous_scale='RdYlGn')
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            st.subheader("Shift Comparison")
            fig2 = px.box(df, x='shift', y='oee_score', color='shift', title="OEE Variation by Shift")
            st.plotly_chart(fig2, use_container_width=True)

# --- PAGE 3: HISTORY ---
elif page == "📜 History Logs":
    st.title("Historical Production Records")
    df = get_data()
    
    if not df.empty:
        # Filtering options
        st.write("Filter and Review Database Entries")
        f_machine = st.multiselect("Filter by Machine", df['machine_name'].unique())
        
        display_df = df.copy()
        if f_machine:
            display_df = display_df[display_df['machine_name'].isin(f_machine)]
            
        st.dataframe(display_df.sort_values(by='timestamp', ascending=False), use_container_width=True)
        
        csv = display_df.to_csv(index=False).encode('utf-8')
        st.download_button("Download Report (CSV)", data=csv, file_name="oee_history.csv")
    else:
        st.warning("No records found in database.")