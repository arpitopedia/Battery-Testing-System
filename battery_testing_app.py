import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
import random
import time
import json
from datetime import datetime, timedelta
import io

# Page configuration
st.set_page_config(
    page_title="Battery Testing System",
    page_icon="🔋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .status-running { color: #28a745; }
    .status-idle { color: #ffc107; }
    .status-stopped { color: #dc3545; }
</style>
""", unsafe_allow_html=True)

# Initialize session state with proper structure
def initialize_session_state():
    if 'cells_data' not in st.session_state:
        st.session_state.cells_data = {}
    if 'tasks_data' not in st.session_state:
        st.session_state.tasks_data = {}
    if 'test_running' not in st.session_state:
        st.session_state.test_running = False
    if 'historical_data' not in st.session_state:
        st.session_state.historical_data = []
    if 'current_task_index' not in st.session_state:
        st.session_state.current_task_index = 0
    if 'initialized' not in st.session_state:
        # Add a sample cell on first run
        add_sample_cell()
        st.session_state.initialized = True

def add_sample_cell():
    """Add a sample cell to get started"""
    cell_key = "sample_cell_nmc"
    specs = get_cell_specifications("nmc")
    st.session_state.cells_data[cell_key] = {
        **specs,
        'voltage': specs['nominal_voltage'],
        'current': 0.0,
        'temp': round(random.uniform(25, 35), 1),
        'capacity': 0.0,
        'timestamp': datetime.now()
    }

def get_cell_specifications(cell_type):
    """Get cell specifications based on type"""
    specs = {
        "lfp": {
            "nominal_voltage": 3.2,
            "min_voltage": 2.8,
            "max_voltage": 3.6,
            "typical_capacity": 100  # Ah
        },
        "nmc": {
            "nominal_voltage": 3.6,
            "min_voltage": 3.2,
            "max_voltage": 4.0,
            "typical_capacity": 80
        },
        "lto": {
            "nominal_voltage": 2.4,
            "min_voltage": 1.5,
            "max_voltage": 2.8,
            "typical_capacity": 60
        }
    }
    return specs.get(cell_type.lower(), specs["nmc"])

def safe_get_cell_value(cell_data, key, default_key=None, default_value=0.0):
    """Safely get cell data value with fallbacks"""
    if key in cell_data:
        return cell_data[key]
    elif default_key and default_key in cell_data:
        return cell_data[default_key]
    else:
        return default_value

def simulate_cell_data(cell_key, task_type="IDLE"):
    """Simulate real-time cell data"""
    if cell_key in st.session_state.cells_data:
        cell = st.session_state.cells_data[cell_key]
        
        # Simulate voltage drift
        base_voltage = safe_get_cell_value(cell, 'voltage', 'nominal_voltage', 3.6)
        voltage_noise = random.uniform(-0.05, 0.05)
        min_v = safe_get_cell_value(cell, 'min_voltage', None, 2.8)
        max_v = safe_get_cell_value(cell, 'max_voltage', None, 4.2)
        
        new_voltage = max(min_v, min(max_v, base_voltage + voltage_noise))
        cell['voltage'] = new_voltage
        
        # Simulate current based on task
        if task_type == "CC_CV":
            cell['current'] = random.uniform(0.8, 1.2) * cell.get('target_current', 1.0)
        elif task_type == "CC_CD":
            cell['current'] = -random.uniform(0.8, 1.2) * cell.get('target_current', 1.0)
        else:  # IDLE
            cell['current'] = random.uniform(-0.1, 0.1)
        
        # Simulate temperature
        cell['temp'] = round(random.uniform(25, 40), 1)
        
        # Calculate capacity
        cell['capacity'] = round(abs(cell['voltage'] * cell['current']), 2)
        
        # Update timestamp
        cell['timestamp'] = datetime.now()

def show_dashboard():
    st.header("📊 System Dashboard")
    
    # System status
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Cells", len(st.session_state.cells_data))
    
    with col2:
        st.metric("Active Tasks", len(st.session_state.tasks_data))
    
    with col3:
        status = "Running" if st.session_state.test_running else "Idle"
        st.metric("System Status", status)
    
    with col4:
        if st.session_state.cells_data:
            temps = [safe_get_cell_value(cell, 'temp', None, 25.0) for cell in st.session_state.cells_data.values()]
            avg_temp = np.mean(temps)
            st.metric("Avg Temperature", f"{avg_temp:.1f}°C")
        else:
            st.metric("Avg Temperature", "N/A")
    
    # Quick actions
    st.subheader("Quick Actions")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔋 Add Quick Cell", use_container_width=True):
            cell_count = len(st.session_state.cells_data) + 1
            cell_key = f"cell_{cell_count}_nmc"
            specs = get_cell_specifications("nmc")
            st.session_state.cells_data[cell_key] = {
                **specs,
                'voltage': specs['nominal_voltage'],
                'current': 0.0,
                'temp': round(random.uniform(25, 35), 1),
                'capacity': 0.0,
                'timestamp': datetime.now()
            }
            st.success(f"Added {cell_key}")
            st.rerun()
    
    with col2:
        if st.button("▶️ Start Test", use_container_width=True):
            if st.session_state.cells_data and st.session_state.tasks_data:
                st.session_state.test_running = True
                st.success("Test started!")
                st.rerun()
            else:
                st.error("Configure cells and tasks first!")
    
    with col3:
        if st.button("⏹️ Stop Test", use_container_width=True):
            st.session_state.test_running = False
            st.info("Test stopped!")
            st.rerun()
    
    # Recent activity
    if st.session_state.cells_data:
        st.subheader("Cell Overview")
        df = pd.DataFrame([
            {
                'Cell': key,
                'Voltage (V)': safe_get_cell_value(cell, 'voltage', 'nominal_voltage', 0.0),
                'Current (A)': safe_get_cell_value(cell, 'current', None, 0.0),
                'Temperature (°C)': safe_get_cell_value(cell, 'temp', None, 0.0),
                'Capacity (Wh)': safe_get_cell_value(cell, 'capacity', None, 0.0)
            }
            for key, cell in st.session_state.cells_data.items()
        ])
        st.dataframe(df, use_container_width=True)

def show_cell_configuration():
    st.header("🔋 Cell Configuration")
    
    # Add new cells
    with st.expander("Add New Cells", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            num_cells = st.number_input("Number of cells to add", min_value=1, max_value=50, value=1)
        
        with col2:
            cell_type = st.selectbox("Cell type", ["LFP", "NMC", "LTO"])
        
        if st.button("Add Cells"):
            for i in range(num_cells):
                cell_count = len(st.session_state.cells_data) + 1
                cell_key = f"cell_{cell_count}_{cell_type.lower()}"
                specs = get_cell_specifications(cell_type.lower())
                
                st.session_state.cells_data[cell_key] = {
                    **specs,
                    'voltage': specs['nominal_voltage'],
                    'current': 0.0,
                    'temp': round(random.uniform(25, 35), 1),
                    'capacity': 0.0,
                    'timestamp': datetime.now()
                }
            
            st.success(f"Added {num_cells} {cell_type} cell(s)")
            st.rerun()
    
    # Configure existing cells
    if st.session_state.cells_data:
        st.subheader("Configure Existing Cells")
        
        for cell_key, cell_data in st.session_state.cells_data.items():
            with st.expander(f"Configure {cell_key}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    current_voltage = safe_get_cell_value(cell_data, 'voltage', 'nominal_voltage', 3.6)
                    new_voltage = st.number_input(
                        f"Voltage (V)", 
                        min_value=0.0, 
                        max_value=5.0, 
                        value=float(current_voltage),
                        step=0.1,
                        key=f"voltage_{cell_key}"
                    )
                
                with col2:
                    current_current = safe_get_cell_value(cell_data, 'current', None, 0.0)
                    new_current = st.number_input(
                        f"Current (A)", 
                        min_value=-50.0, 
                        max_value=50.0, 
                        value=float(current_current),
                        step=0.1,
                        key=f"current_{cell_key}"
                    )
                
                with col3:
                    if st.button(f"Update {cell_key}", key=f"update_{cell_key}"):
                        st.session_state.cells_data[cell_key]['voltage'] = new_voltage
                        st.session_state.cells_data[cell_key]['current'] = new_current
                        st.session_state.cells_data[cell_key]['capacity'] = round(abs(new_voltage * new_current), 2)
                        st.success(f"Updated {cell_key}")
                        st.rerun()
                
                # Delete cell option
                if st.button(f"🗑️ Delete {cell_key}", key=f"delete_{cell_key}"):
                    del st.session_state.cells_data[cell_key]
                    st.success(f"Deleted {cell_key}")
                    st.rerun()

def show_test_configuration():
    st.header("⚙️ Test Configuration")
    
    # Preset configurations
    st.subheader("Test Presets")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("Charge Test", use_container_width=True):
            load_preset("charge")
    
    with col2:
        if st.button("Discharge Test", use_container_width=True):
            load_preset("discharge")
    
    with col3:
        if st.button("Cycle Test", use_container_width=True):
            load_preset("cycle")
    
    # Manual task configuration
    with st.expander("Add Custom Task", expanded=True):
        task_type = st.selectbox("Task Type", ["CC_CV", "CC_CD", "IDLE"])
        
        if task_type == "CC_CV":
            col1, col2 = st.columns(2)
            with col1:
                cc_value = st.number_input("CC Value (A)", value=1.0)
                cv_voltage = st.number_input("CV Voltage (V)", value=4.0)
            with col2:
                current = st.number_input("Current (A)", value=1.0)
                duration = st.number_input("Duration (seconds)", value=3600)
            
            task_data = {
                "task_type": "CC_CV",
                "cc_value": cc_value,
                "cv_voltage": cv_voltage,
                "current": current,
                "duration": duration
            }
        
        elif task_type == "CC_CD":
            col1, col2 = st.columns(2)
            with col1:
                cc_value = st.number_input("CC Value (A)", value=1.0)
                voltage = st.number_input("Discharge Voltage (V)", value=3.0)
            with col2:
                capacity = st.number_input("Capacity (Ah)", value=10.0)
                duration = st.number_input("Duration (seconds)", value=3600)
            
            task_data = {
                "task_type": "CC_CD",
                "cc_value": cc_value,
                "voltage": voltage,
                "capacity": capacity,
                "duration": duration
            }
        
        else:  # IDLE
            duration = st.number_input("Duration (seconds)", value=300)
            task_data = {
                "task_type": "IDLE",
                "duration": duration
            }
        
        if st.button("Add Task"):
            task_key = f"task_{len(st.session_state.tasks_data) + 1}"
            st.session_state.tasks_data[task_key] = task_data
            st.success(f"Added {task_key}")
            st.rerun()
    
    # Display configured tasks
    if st.session_state.tasks_data:
        st.subheader("Configured Tasks")
        for task_key, task_data in st.session_state.tasks_data.items():
            with st.expander(f"{task_key}: {task_data['task_type']}"):
                st.json(task_data)
                if st.button(f"Delete {task_key}", key=f"del_task_{task_key}"):
                    del st.session_state.tasks_data[task_key]
                    st.rerun()

def load_preset(preset_type):
    """Load predefined test configurations"""
    st.session_state.tasks_data.clear()
    
    if preset_type == "charge":
        st.session_state.tasks_data = {
            "task_1": {"task_type": "CC_CV", "cc_value": 1.0, "cv_voltage": 4.0, "current": 1.0, "duration": 7200},
            "task_2": {"task_type": "IDLE", "duration": 300}
        }
    elif preset_type == "discharge":
        st.session_state.tasks_data = {
            "task_1": {"task_type": "CC_CD", "cc_value": 1.0, "voltage": 3.0, "capacity": 10.0, "duration": 3600}
        }
    elif preset_type == "cycle":
        st.session_state.tasks_data = {
            "task_1": {"task_type": "CC_CV", "cc_value": 1.0, "cv_voltage": 4.0, "current": 1.0, "duration": 3600},
            "task_2": {"task_type": "IDLE", "duration": 300},
            "task_3": {"task_type": "CC_CD", "cc_value": 1.0, "voltage": 3.0, "capacity": 10.0, "duration": 3600}
        }
    
    st.success(f"Loaded {preset_type} preset")
    st.rerun()

def show_live_monitoring():
    st.header("📈 Live Monitoring")
    
    if not st.session_state.cells_data:
        st.warning("No cells configured. Please add cells first.")
        return
    
    # Control buttons
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("▶️ Start Monitoring"):
            st.session_state.test_running = True
            st.rerun()
    
    with col2:
        if st.button("⏸️ Pause"):
            st.session_state.test_running = False
            st.rerun()
    
    with col3:
        auto_refresh = st.checkbox("Auto Refresh", value=True)
    
    # Create placeholder for live data
    placeholder = st.empty()
    
    # Simulate live data updates
    if st.session_state.test_running and auto_refresh:
        # Update cell data
        current_task = list(st.session_state.tasks_data.values())[0] if st.session_state.tasks_data else {"task_type": "IDLE"}
        
        for cell_key in st.session_state.cells_data:
            simulate_cell_data(cell_key, current_task["task_type"])
        
        # Store historical data
        timestamp = datetime.now()
        for cell_key, cell_data in st.session_state.cells_data.items():
            st.session_state.historical_data.append({
                'timestamp': timestamp,
                'cell': cell_key,
                'voltage': safe_get_cell_value(cell_data, 'voltage', 'nominal_voltage', 0.0),
                'current': safe_get_cell_value(cell_data, 'current', None, 0.0),
                'temperature': safe_get_cell_value(cell_data, 'temp', None, 0.0),
                'capacity': safe_get_cell_value(cell_data, 'capacity', None, 0.0)
            })
        
        # Keep only last 1000 data points
        if len(st.session_state.historical_data) > 1000:
            st.session_state.historical_data = st.session_state.historical_data[-1000:]
    
    # Display live charts
    with placeholder.container():
        if st.session_state.historical_data:
            df = pd.DataFrame(st.session_state.historical_data)
            
            # Create subplots
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=('Voltage vs Time', 'Current vs Time', 'Temperature vs Time', 'Capacity vs Time'),
                specs=[[{"secondary_y": False}, {"secondary_y": False}],
                       [{"secondary_y": False}, {"secondary_y": False}]]
            )
            
            colors = px.colors.qualitative.Set1
            
            for i, cell in enumerate(df['cell'].unique()):
                cell_data = df[df['cell'] == cell]
                color = colors[i % len(colors)]
                
                fig.add_trace(
                    go.Scatter(x=cell_data['timestamp'], y=cell_data['voltage'], 
                             name=f'{cell} Voltage', line=dict(color=color)),
                    row=1, col=1
                )
                
                fig.add_trace(
                    go.Scatter(x=cell_data['timestamp'], y=cell_data['current'], 
                             name=f'{cell} Current', line=dict(color=color)),
                    row=1, col=2
                )
                
                fig.add_trace(
                    go.Scatter(x=cell_data['timestamp'], y=cell_data['temperature'], 
                             name=f'{cell} Temp', line=dict(color=color)),
                    row=2, col=1
                )
                
                fig.add_trace(
                    go.Scatter(x=cell_data['timestamp'], y=cell_data['capacity'], 
                             name=f'{cell} Capacity', line=dict(color=color)),
                    row=2, col=2
                )
            
            fig.update_layout(height=600, showlegend=True)
            fig.update_xaxes(title_text="Time")
            fig.update_yaxes(title_text="Voltage (V)", row=1, col=1)
            fig.update_yaxes(title_text="Current (A)", row=1, col=2)
            fig.update_yaxes(title_text="Temperature (°C)", row=2, col=1)
            fig.update_yaxes(title_text="Capacity (Wh)", row=2, col=2)
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Real-time metrics
            st.subheader("Current Readings")
            cols = st.columns(len(st.session_state.cells_data))
            
            for i, (cell_key, cell_data) in enumerate(st.session_state.cells_data.items()):
                with cols[i]:
                    voltage = safe_get_cell_value(cell_data, 'voltage', 'nominal_voltage', 0.0)
                    current = safe_get_cell_value(cell_data, 'current', None, 0.0)
                    temp = safe_get_cell_value(cell_data, 'temp', None, 0.0)
                    capacity = safe_get_cell_value(cell_data, 'capacity', None, 0.0)
                    
                    st.metric(f"{cell_key} Voltage", f"{voltage:.2f}V")
                    st.metric(f"{cell_key} Current", f"{current:.2f}A")
                    st.metric(f"{cell_key} Temperature", f"{temp:.1f}°C")
                    st.metric(f"{cell_key} Capacity", f"{capacity:.2f}Wh")
        
        else:
            st.info("No data available yet. Start monitoring to see live data.")
    
    # Auto-refresh for live monitoring
    if st.session_state.test_running and auto_refresh:
        time.sleep(1)
        st.rerun()

def show_data_analysis():
    st.header("📊 Data Analysis")
    
    if not st.session_state.historical_data:
        st.warning("No historical data available. Run some tests first!")
        return
    
    df = pd.DataFrame(st.session_state.historical_data)
    
    # Summary statistics
    st.subheader("Summary Statistics")
    summary_stats = df.groupby('cell').agg({
        'voltage': ['mean', 'min', 'max', 'std'],
        'current': ['mean', 'min', 'max', 'std'],
        'temperature': ['mean', 'min', 'max', 'std'],
        'capacity': ['mean', 'min', 'max', 'std']
    }).round(3)
    
    st.dataframe(summary_stats, use_container_width=True)
    
    # Historical trends
    st.subheader("Historical Trends")
    
    metric = st.selectbox("Select metric to analyze", 
                         ['voltage', 'current', 'temperature', 'capacity'])
    
    fig = go.Figure()
    colors = px.colors.qualitative.Set1
    
    for i, cell in enumerate(df['cell'].unique()):
        cell_data = df[df['cell'] == cell]
        fig.add_trace(go.Scatter(
            x=cell_data['timestamp'],
            y=cell_data[metric],
            mode='lines',
            name=cell,
            line=dict(color=colors[i % len(colors)])
        ))
    
    fig.update_layout(
        title=f"{metric.title()} Over Time",
        xaxis_title="Time",
        yaxis_title=metric.title(),
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)

def show_export_reports():
    st.header("📤 Export & Reports")
    
    if not st.session_state.historical_data:
        st.warning("No data to export. Run some tests first!")
        return
    
    df = pd.DataFrame(st.session_state.historical_data)
    
    # Export options
    st.subheader("Export Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # CSV export
        csv = df.to_csv(index=False)
        st.download_button(
            label="📄 Download as CSV",
            data=csv,
            file_name=f"battery_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    with col2:
        # JSON export
        json_data = df.to_json(orient='records', date_format='iso')
        st.download_button(
            label="📋 Download as JSON",
            data=json_data,
            file_name=f"battery_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )
    
    # Generate report
    st.subheader("Generate Report")
    
    if st.button("Generate Summary Report"):
        report = generate_summary_report(df)
        st.text_area("Summary Report", report, height=300)
        
        # Download report
        st.download_button(
            label="📝 Download Report",
            data=report,
            file_name=f"battery_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain"
        )

def generate_summary_report(df):
    """Generate a summary report"""
    report = f"""
BATTERY TESTING SYSTEM - SUMMARY REPORT
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'='*50}

TEST SUMMARY:
- Total data points: {len(df)}
- Test duration: {df['timestamp'].max() - df['timestamp'].min()}
- Cells tested: {', '.join(df['cell'].unique())}

CELL PERFORMANCE:
"""
    
    for cell in df['cell'].unique():
        cell_data = df[df['cell'] == cell]
        report += f"""
{cell.upper()}:
- Average Voltage: {cell_data['voltage'].mean():.3f}V
- Voltage Range: {cell_data['voltage'].min():.3f}V - {cell_data['voltage'].max():.3f}V
- Average Current: {cell_data['current'].mean():.3f}A
- Average Temperature: {cell_data['temperature'].mean():.1f}°C
- Peak Capacity: {cell_data['capacity'].max():.3f}Wh
"""
    
    report += f"""
{'='*50}
Report generated by Battery Testing System
"""
    return report

def main():
    # Initialize session state first
    initialize_session_state()
    
    st.markdown('<h1 class="main-header">🔋 Professional Battery Testing System</h1>', 
                unsafe_allow_html=True)
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox("Select Page", [
        "Dashboard", 
        "Cell Configuration", 
        "Test Configuration", 
        "Live Monitoring", 
        "Data Analysis", 
        "Export & Reports"
    ])
    
    if page == "Dashboard":
        show_dashboard()
    elif page == "Cell Configuration":
        show_cell_configuration()
    elif page == "Test Configuration":
        show_test_configuration()
    elif page == "Live Monitoring":
        show_live_monitoring()
    elif page == "Data Analysis":
        show_data_analysis()
    elif page == "Export & Reports":
        show_export_reports()

if __name__ == "__main__":
    main()