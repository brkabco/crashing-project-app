import streamlit as st
import pandas as pd
import numpy as np
from modules.data_loader import load_data, get_summary_metrics
from modules.cpm import run_cpm
from modules.crashing import initialize_crashing_params, optimize_crashing
from modules.diagrams import draw_network_diagram
from modules.export import download_button

# Page Config
st.set_page_config(page_title="Crashing Project Optimizer", layout="wide")

st.title("🏗️ Crashing Project Optimizer")

# Session State Initialization
if 'raw_df' not in st.session_state:
    df, error = load_data("data/standardised_project_tasks.csv")
    if error:
        st.error(error)
        st.stop()
    st.session_state.raw_df = df

if 'subset_df' not in st.session_state:
    st.session_state.subset_df = st.session_state.raw_df.head(100).copy()

if 'crashing_params_df' not in st.session_state:
    st.session_state.crashing_params_df = initialize_crashing_params(st.session_state.subset_df.copy())

# Sidebar Navigation
page = st.sidebar.selectbox("Go to", [
    "1. Overview", 
    "2. Dataset Explorer", 
    "3. Critical Path Analysis", 
    "4. Crashing Optimization", 
    "5. Network Diagram", 
    "6. Export Results"
])

# 1. Overview
if page == "1. Overview":
    st.header("Project Overview")
    metrics = get_summary_metrics(st.session_state.raw_df)
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Tasks", metrics['num_tasks'])
    col2.metric("Total Original Cost", f"€{metrics['total_cost']:,.2f}")
    col3.metric("Total Sequential Duration", f"{metrics['total_sequential_duration']} days")
    
    col1, col2 = st.columns(2)
    col1.metric("Tasks with Dependencies", metrics['tasks_with_deps'])
    col2.metric("Tasks without Dependencies", metrics['tasks_without_deps'])
    
    st.info("""
    ### Welcome to the Crashing Project Optimizer!
    This tool helps you analyze project schedules and optimize them through 'crashing'.
    - Use the **Dataset Explorer** to filter or select specific tasks.
    - Check the **Critical Path Analysis** to see the project's current schedule.
    - Use **Crashing Optimization** to find the most cost-effective way to shorten your project.
    - Visualize your project in the **Network Diagram**.
    """)

# 2. Dataset Explorer
elif page == "2. Dataset Explorer":
    st.header("Dataset Explorer")
    
    df = st.session_state.raw_df.copy()
    
    # Search
    search = st.text_input("Search by Task_ID or Task_Name")
    if search:
        df = df[df['Task_ID'].str.contains(search, case=False) | df['Task_Name'].str.contains(search, case=False)]
    
    # Filters
    col1, col2 = st.columns(2)
    min_cost = float(df['Cost'].min())
    max_cost = float(df['Cost'].max())
    cost_range = col1.slider("Cost Range", min_cost, max_cost, (min_cost, max_cost))
    
    min_dur = int(df['Duration'].min())
    max_dur = int(df['Duration'].max())
    dur_range = col2.slider("Duration Range", min_dur, max_dur, (min_dur, max_dur))
    
    df = df[(df['Cost'] >= cost_range[0]) & (df['Cost'] <= cost_range[1])]
    df = df[(df['Duration'] >= dur_range[0]) & (df['Duration'] <= dur_range[1])]
    
    st.write(f"Showing {len(df)} tasks")
    
    # Selection
    num_to_select = st.number_input("Select first N tasks for analysis", min_value=1, max_value=len(df), value=min(100, len(df)))
    
    if st.button("Apply Selection"):
        st.session_state.subset_df = df.head(num_to_select).copy()
        st.session_state.crashing_params_df = initialize_crashing_params(st.session_state.subset_df.copy())
        st.success(f"Analysis subset updated with {num_to_select} tasks.")
    
    if len(st.session_state.subset_df) > 150:
        st.warning("⚠️ Warning: More than 150 tasks selected. Network visualization will be disabled for performance.")
    
    st.dataframe(df.head(1000)) # Show preview

# 3. Critical Path Analysis
elif page == "3. Critical Path Analysis":
    st.header("Critical Path Analysis")
    
    cpm_df, error, warnings = run_cpm(st.session_state.subset_df)
    
    if warnings:
        for w in warnings[:5]: st.warning(w)
        if len(warnings) > 5: st.warning(f"...and {len(warnings)-5} more warnings.")

    if error:
        st.error(error)
    else:
        st.metric("Total Project Duration", f"{cpm_df['EF'].max()} days")
        
        # Highlight critical tasks
        def highlight_critical(row):
            return ['background-color: #ffcccc' if row.Critical else '' for _ in row]
        
        st.dataframe(cpm_df.style.apply(highlight_critical, axis=1))

# 4. Crashing Optimization
elif page == "4. Crashing Optimization":
    st.header("Crashing Optimization")
    
    st.subheader("1. Configure Crashing Assumptions")
    st.write("Edit Min_Duration and Crash_Cost_Per_Day if needed.")
    
    edited_df = st.data_editor(st.session_state.crashing_params_df[[
        'Task_ID', 'Task_Name', 'Cost', 'Duration', 'Min_Duration', 'Crash_Cost_Per_Day'
    ]], key="params_editor")
    
    st.session_state.crashing_params_df.update(edited_df)
    
    st.subheader("2. Run Optimization")
    col1, col2, col3 = st.columns(3)
    
    cpm_init, _, _ = run_cpm(st.session_state.subset_df)
    current_dur = cpm_init['EF'].max()
    
    target_dur = col1.number_input("Target Duration (days)", min_value=1, value=int(current_dur * 0.8))
    budget = col2.number_input("Maximum Crashing Budget (€)", min_value=0.0, value=float(st.session_state.subset_df['Cost'].sum() * 0.2))
    agg_factor = col3.slider("Crashing Aggressiveness Factor", 0.5, 2.0, 1.0)
    
    if st.button("🚀 Optimize Project Schedule"):
        results, error = optimize_crashing(st.session_state.crashing_params_df, target_dur, budget, agg_factor)
        
        if error:
            st.error(error)
        else:
            st.session_state.optimization_results = results
            
            # Show Results Summary
            st.success(f"Optimization Status: {results['feasibility_status']}")
            
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Original Duration", f"{results['original_duration']} days")
            c2.metric("Optimized Duration", f"{results['optimized_duration']} days")
            c3.metric("Original Cost", f"€{results['original_cost']:,.2f}")
            c4.metric("Optimized Cost", f"€{results['optimized_cost']:,.2f}")
            
            st.metric("Total Added Cost", f"€{results['total_added_cost']:,.2f}")
            
            # Show tables
            st.subheader("Crashing Actions Log")
            st.dataframe(results['crashing_log'])
            
            st.subheader("Final Optimized Schedule")
            st.dataframe(results['final_cpm_table'])

# 5. Network Diagram
elif page == "5. Network Diagram":
    st.header("Network Diagram")
    
    # Use optimized schedule if available, otherwise original
    if 'optimization_results' in st.session_state:
        df_to_draw = st.session_state.optimization_results['final_cpm_table']
        st.info("Showing diagram for the Optimized Schedule.")
    else:
        df_to_draw, error, _ = run_cpm(st.session_state.subset_df)
        if error:
            st.error(error)
            st.stop()
        st.info("Showing diagram for the Original Schedule.")
        
    fig, error = draw_network_diagram(df_to_draw)
    
    if error:
        st.warning(error)
    else:
        st.plotly_chart(fig, use_container_width=True)

# 6. Export Results
elif page == "6. Export Results":
    st.header("Export Results")
    
    if 'optimization_results' not in st.session_state:
        st.warning("No optimization results found. Please run the optimizer first.")
    else:
        res = st.session_state.optimization_results
        
        st.subheader("Download Data")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            download_button(res['final_cpm_table'], "final_optimized_schedule.csv", "Download Optimized Schedule")
        
        with col2:
            download_button(res['crashing_log'], "crashing_log.csv", "Download Crashing Log")
            
        with col3:
            critical_path = res['final_cpm_table'][res['final_cpm_table']['Critical'] == True]
            download_button(critical_path, "critical_path.csv", "Download Critical Path")
            
        st.subheader("Optimization Summary")
        st.write(f"**Feasibility:** {res['feasibility_status']}")
        st.write(f"**Duration Reduction:** {res['original_duration'] - res['optimized_duration']} days")
        st.write(f"**Cost Increase:** €{res['total_added_cost']:,.2f}")
