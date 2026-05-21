import pandas as pd
import numpy as np
import math
from modules.cpm import run_cpm

def initialize_crashing_params(df):
    """
    Initialize default crashing parameters: Min_Duration and Crash_Cost_Per_Day.
    """
    df['Min_Duration'] = df['Duration'].apply(lambda d: max(1, math.floor(d * 0.6)))
    df['Crash_Cost_Per_Day'] = df['Cost'] * 0.08
    df['Max_Crash_Days'] = df['Duration'] - df['Min_Duration']
    return df

def optimize_crashing(df, target_duration, budget, aggressiveness):
    """
    Iterative crashing optimization algorithm.
    """
    # 1. Initial State
    current_df = df.copy()
    original_df = df.copy()
    
    # Ensure Predecessors column is present if not already
    if 'Predecessors' not in current_df.columns:
        def parse_deps(dep_str):
            if not dep_str: return []
            return [d.strip() for d in str(dep_str).split(',') if d.strip()]
        current_df['Predecessors'] = current_df['Dependencies'].apply(parse_deps)

    initial_cpm, error, _ = run_cpm(current_df)
    if error:
        return None, error

    original_duration = initial_cpm['EF'].max()
    original_total_cost = current_df['Cost'].sum()
    
    current_total_added_cost = 0
    crashing_log = []
    
    current_duration = original_duration
    
    # 2. Optimization Loop
    while current_duration > target_duration:
        # Run CPM to find current critical path
        cpm_df, error, _ = run_cpm(current_df)
        if error:
            break
            
        current_duration = cpm_df['EF'].max()
        if current_duration <= target_duration:
            break
            
        # Filter critical tasks that can be crashed further
        critical_tasks = cpm_df[cpm_df['Critical'] == True]['Task_ID'].tolist()
        crashable_tasks = current_df[
            (current_df['Task_ID'].isin(critical_tasks)) & 
            (current_df['Duration'] > current_df['Min_Duration'])
        ]
        
        if crashable_tasks.empty:
            break
            
        # Select the critical task with the lowest Crash_Cost_Per_Day
        best_task_to_crash = crashable_tasks.sort_values(by='Crash_Cost_Per_Day').iloc[0]
        task_id = best_task_to_crash['Task_ID']
        crash_cost = best_task_to_crash['Crash_Cost_Per_Day'] * aggressiveness
        
        # Check budget
        if current_total_added_cost + crash_cost > budget:
            break
            
        # Apply crashing
        idx = current_df[current_df['Task_ID'] == task_id].index[0]
        current_df.at[idx, 'Duration'] -= 1
        current_total_added_cost += crash_cost
        
        crashing_log.append({
            'Step': len(crashing_log) + 1,
            'Task_ID': task_id,
            'Action': f"Crashed {task_id} by 1 day",
            'Cost_Added': crash_cost,
            'New_Task_Duration': current_df.at[idx, 'Duration'],
            'Estimated_Project_Duration': current_duration - 1 # Approximation, will be corrected in next loop
        })

    # Final CPM calculation
    final_cpm_df, _, _ = run_cpm(current_df)
    optimized_duration = final_cpm_df['EF'].max()
    optimized_total_cost = original_total_cost + current_total_added_cost
    
    feasibility = "Feasible" if optimized_duration <= target_duration else "Partially Optimized (Target not reached)"
    if current_total_added_cost > budget:
        feasibility = "Infeasible (Budget exceeded)"

    results = {
        'original_duration': original_duration,
        'optimized_duration': optimized_duration,
        'original_cost': original_total_cost,
        'optimized_cost': optimized_total_cost,
        'total_added_cost': current_total_added_cost,
        'crashing_log': pd.DataFrame(crashing_log),
        'final_cpm_table': final_cpm_df,
        'feasibility_status': feasibility
    }
    
    return results, None
