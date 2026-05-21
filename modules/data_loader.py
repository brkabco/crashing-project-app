import pandas as pd
import numpy as np

def load_data(file_path):
    """
    Load task data from CSV and perform initial cleaning and validation.
    """
    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        return None, f"Error loading CSV: {e}"

    required_columns = ['Task_ID', 'Task_Name', 'Cost', 'Duration', 'Dependencies']
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        return None, f"Missing columns: {', '.join(missing_cols)}"

    # Basic cleaning
    df['Task_ID'] = df['Task_ID'].astype(str).str.strip()
    df['Dependencies'] = df['Dependencies'].fillna('').astype(str).str.strip()
    
    # Numeric conversion
    df['Cost'] = pd.to_numeric(df['Cost'], errors='coerce').fillna(0.0)
    df['Duration'] = pd.to_numeric(df['Duration'], errors='coerce').fillna(0.0)
    
    # Parse dependencies into lists
    def parse_deps(dep_str):
        if not dep_str:
            return []
        return [d.strip() for d in str(dep_str).split(',') if d.strip()]

    df['Predecessors'] = df['Dependencies'].apply(parse_deps)
    
    return df, None

def get_summary_metrics(df):
    """
    Calculate summary metrics for the dataset.
    """
    metrics = {
        'num_tasks': len(df),
        'total_cost': df['Cost'].sum(),
        'total_sequential_duration': df['Duration'].sum(),
        'tasks_with_deps': df[df['Dependencies'] != ''].shape[0],
        'tasks_without_deps': df[df['Dependencies'] == ''].shape[0]
    }
    return metrics
