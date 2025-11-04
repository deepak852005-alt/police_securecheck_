import streamlit as st
import pandas as pd
import mysql.connector
import plotly.express as px
from datetime import date, time
# ---------------------------
# Database Connection
# ---------------------------
st.set_page_config(page_title="Police Data Dashboard", layout="wide")


# ✅ Database Connection Function
def create_database_connection():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="deepak@2005",   # your password
            database="securecheck"
        )
        return conn
    except mysql.connector.Error as e:
        st.error(f"❌ Database connection failed: {e}")
        return None

# ✅ Safe conversion for optional integers
def safe_int(value):
    try:
        return int(value)
    except:
        return None


# ---------------------------
# Fetch Data from Database
# ---------------------------
def fetch_data(query):
    connection = create_database_connection()
    if connection:
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(query)
                result = cursor.fetchall()
                df = pd.DataFrame(result)
                return df
        finally:
            connection.close()
    return pd.DataFrame()


# ---------------------------
# Streamlit UI
# ---------------------------


st.title("🚔 Police Data Dashboard")
st.markdown("Visualizing Police Data from MySQL Database")

# ---------------------------
# Full Data Table
# ---------------------------
st.header("Full Police Data Table")
query = "SELECT * FROM traffic_stops"
data_df = fetch_data(query)

if not data_df.empty:
    st.dataframe(data_df, use_container_width=True)
else:
    st.error("❌ No data found in the table or invalid table name.")


# ---------------------------
# Quick Metrics
# ---------------------------
st.header("Quick Metrics")

if not data_df.empty:
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Stops", data_df.shape[0])

    with col2:
        arrests = data_df[data_df['stop_outcome'] == 'Arrest'].shape[0]
        st.metric("Total Arrests", arrests)

    with col3:
        warnings = data_df[data_df['stop_outcome'] == 'Warning'].shape[0]
        st.metric("Total Warnings", warnings)

    with col4:
        drugs_related = data_df[data_df['violation'] == True].shape[0]
        st.metric("Drug Related Stops", drugs_related)
else:
    st.warning("No data found in the table.")

# ---------------------------
# Charts
# ---------------------------
st.header("📊 Data Visualizations")

tab1, tab2 = st.tabs(["🚓 Stop Outcomes", "⚠️ Reasons for Stop"])

# ------------------- STOP OUTCOMES -------------------
with tab1:
    if not data_df.empty:
        # handle different possible column names
        if 'stop_outcome' in data_df.columns:
            col_name = 'stop_outcome'
        elif 'outcome' in data_df.columns:
            col_name = 'outcome'
        else:
            col_name = None

        if col_name:
            outcome_counts = data_df[col_name].value_counts().reset_index()
            outcome_counts.columns = ['Outcome', 'Count']

            fig1 = px.bar(
                outcome_counts,
                x='Outcome',
                y='Count',
                color='Outcome',
                title='🚔 Distribution of Stop Outcomes',
                text='Count'
            )
            fig1.update_layout(
                xaxis_title="Stop Outcome",
                yaxis_title="Number of Stops",
                showlegend=False,
                template="plotly_white"
            )
            st.plotly_chart(fig1, use_container_width=True)
        else:
            st.warning("⚠️ No column named 'stop_outcome' or 'outcome' found in data.")
    else:
        st.error("❌ No data available for Stop Outcomes.")


with tab2:
    st.subheader("🔮 Predict Stop Outcome & Violation Type")

    conn = create_database_connection()
    if conn:
        try:
            df = pd.read_sql("SELECT * FROM traffic_stops", conn)

            if not df.empty:
                # Convert categorical to numeric
                le = LabelEncoder()
                for col in ['driver_gender', 'driver_race', 'violation', 'stop_outcome']:
                    if col in df.columns:
                        df[col] = le.fit_transform(df[col].astype(str))

                # Prepare data
                X = df[['driver_gender', 'driver_age', 'driver_race', 'violation']]
                y_outcome = df['stop_outcome']

                # Split and train
                X_train, X_test, y_train, y_test = train_test_split(X, y_outcome, test_size=0.2, random_state=42)
                model = RandomForestClassifier()
                model.fit(X_train, y_train)

                # Input fields for prediction
                st.markdown("### 🧠 Enter Details for Prediction")
                pred_gender = st.selectbox("Driver Gender", ["Male", "Female"])
                pred_age = st.number_input("Driver Age", min_value=18, max_value=100)
                pred_race = st.text_input("Driver Race")
                pred_reason = st.text_input("Reason for Stop (Violation)")

                predict_btn = st.button("🔮 Predict Now")

                if predict_btn:
                    input_data = pd.DataFrame({
                        'driver_gender': [le.fit_transform([pred_gender])[0]],
                        'driver_age': [pred_age],
                        'driver_race': [le.fit_transform([pred_race])[0]],
                        'violation': [le.fit_transform([pred_reason])[0]]
                    })
                    pred_result = model.predict(input_data)[0]
                    decoded_result = le.inverse_transform([pred_result])[0]
                    st.success(f"🚔 Predicted Outcome: **{decoded_result}**")

            else:
                st.warning("⚠️ No data available for prediction.")
        except Exception as e:
            st.error(f"❌ Error loading or predicting data: {e}")


# ---------------------------
# Advanced Query
# ---------------------------
st.header("Advanced Query")

selected_outcome = st.selectbox(
    "Select a query to run:",
    [
        "Top 5 Locations with Most Arrests",
        "Monthly Stop Counts",
        "Yearly Stop Counts",
        "Top 5 Reasons for Stops",
        "Number of Arrests vs Warnings",
    ]
)

query_map = { 
  "Top 5 Locations with Most Arrests": """
    SELECT country_name AS location, COUNT(*) AS arrest_count 
    FROM traffic_stops 
    WHERE stop_outcome = 'Arrest' 
    GROUP BY country_name 
    ORDER BY arrest_count DESC 
    LIMIT 5
  """,
  "Monthly Stop Counts": """
    SELECT MONTH(stop_date) AS month, COUNT(*) AS stop_count 
    FROM traffic_stops 
    GROUP BY month 
    ORDER BY month
  """,
  "Yearly Stop Counts": """
    SELECT YEAR(stop_date) AS year, COUNT(*) AS stop_count 
    FROM traffic_stops 
    GROUP BY year 
    ORDER BY year
  """,
  "Top 5 Reasons for Stops": """
    SELECT violation AS stop_reason, COUNT(*) AS stop_count 
    FROM traffic_stops 
    GROUP BY violation 
    ORDER BY stop_count DESC 
    LIMIT 5
  """,
  "Number of Arrests vs Warnings": """
    SELECT stop_outcome, COUNT(*) AS count 
    FROM traffic_stops 
    WHERE stop_outcome IN ('Arrest', 'Warning') 
    GROUP BY stop_outcome
  """,
  "Most Common Age Group Stopped": """
    SELECT driver_age, COUNT(*) AS count 
    FROM traffic_stops 
    GROUP BY driver_age 
    ORDER BY count DESC 
    LIMIT 1
  """,
  "Count of Stops by Gender": """
    SELECT driver_gender, COUNT(*) AS count 
    FROM traffic_stops 
    GROUP BY driver_gender
  """
}


if st.button("Run Query"):
    result_df = fetch_data(query_map[selected_outcome])
    if not result_df.empty:
        st.write(f"### Results for: {selected_outcome}")
        st.dataframe(result_df)
    else:
        st.warning("No data returned for the selected query.")

st.title("📝 Add New Police Log & Predict Outcome and Violation")

with st.form("add_log_form"):
    stop_date = st.date_input("Stop Date")
    stop_time = st.time_input("Stop Time")
    location = st.text_input("Location")
    officer_name = st.selectbox("Officer Name", ["Deepak", "Prince", "Nithish", "Chandru"])
    vehicle_number = st.text_input("Vehicle Number (e.g., TN23A4567)")
    driver_gender = st.selectbox("Driver Gender", ["Male", "Female"])
    driver_age_raw = st.number_input(
        "Driver Age (Raw)",
        min_value=16,
        max_value=100,
        value=25,
        step=1,
        help="Use + or - to increase or decrease the raw age"
    )

    driver_age = st.number_input(
        "Driver Age (Processed)",
        min_value=16,
        max_value=100,
        value=25,
        step=1,
        help="Use + or - to adjust the processed age"
    )

    driver_race = st.text_input("Driver Race")
    reason_for_stop = st.text_input("Reason for Stop")
    outcome = st.selectbox("Outcome", ["Warning", "Arrest", "Citation", "No Action"])
    
    submitted = st.form_submit_button("Predict Stop Outcome & Violation")
   

 # --- On Submit ---
if submitted:
    conn = create_database_connection()
    if conn:
        try:
            cursor = conn.cursor()
            insert_query = """
            INSERT INTO traffic_stops (
                stop_date, stop_time, location, driver_gender, driver_age_raw,
                driver_age, driver_race, violation_raw, violation,
                search_conducted, search_type, stop_outcome
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """

            values = (
                stop_date,
                stop_time,
                location,
                driver_gender,
                safe_int(driver_age_raw),
                safe_int(driver_age),
                driver_race if driver_race else None,
                reason_for_stop,
                reason_for_stop,
                0,
                "",
                outcome
            )

            cursor.execute(insert_query, values)
            conn.commit()
           

        except Exception as e:
            st.error(f"❌ Error inserting data: {e}")

        finally:
            cursor.close()
            conn.close()

            # --- Dummy Prediction (for now) ---
        predicted_violation = reason_for_stop
        predicted_outcome = outcome
        stop_duration = "15 minutes"

        # ✅ Prediction Summary Display
        st.markdown("### 🚓 Prediction Summary")
        st.markdown(f"- **Predicted Violation:** {predicted_violation}")
        st.markdown(f"- **Predicted Stop Outcome:** {predicted_outcome}")
        st.markdown(f"""🧾 A {driver_age}-year-old {driver_gender.lower()} driver in {location} was stopped at {stop_time.strftime("%I:%M %p")} on {stop_date}.
        No search was conducted, and the stop was not drug-related.  
        Stop duration: **{stop_duration}**. Vehicle Number: **{vehicle_number if vehicle_number else '****'}**.
        """)

# ---------------------------
# Footer
# ---------------------------
st.markdown("---")
st.markdown("© 2025 Deepak — All rights reserved.")
