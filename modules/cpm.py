import pandas as pd
import networkx as nx
import streamlit as st

def run_cpm(df):
    """
    Perform Critical Path Method analysis on the provided task dataframe.
    """
    # 1. Build directed graph
    G = nx.DiGraph()
    tasks_in_subset = set(df['Task_ID'])
    warnings = []

    for _, row in df.iterrows():
        task_id = row['Task_ID']
        G.add_node(task_id, duration=row['Duration'])
        
        for pred in row['Predecessors']:
            if pred in tasks_in_subset:
                G.add_edge(pred, task_id)
            else:
                warnings.append(f"Task {task_id} has predecessor {pred} which is not in the selected subset.")

    # 2. Validate no cycles
    if not nx.is_directed_acyclic_graph(G):
        return None, "The project graph contains cycles (circular dependencies). CPM cannot be calculated.", warnings

    # 3. Topological sort
    try:
        topo_order = list(nx.topological_sort(G))
    except nx.NetworkXUnfeasible:
        return None, "Graph error: Not a DAG.", warnings

    # 4. Forward Pass (Early Start/Finish)
    es = {node: 0 for node in G.nodes()}
    ef = {node: 0 for node in G.nodes()}

    for node in topo_order:
        predecessors = list(G.predecessors(node))
        if not predecessors:
            es[node] = 0
        else:
            es[node] = max(ef[p] for p in predecessors)
        ef[node] = es[node] + G.nodes[node]['duration']

    project_duration = max(ef.values()) if ef else 0

    # 5. Backward Pass (Late Start/Finish)
    ls = {node: project_duration for node in G.nodes()}
    lf = {node: project_duration for node in G.nodes()}

    for node in reversed(topo_order):
        successors = list(G.successors(node))
        if not successors:
            lf[node] = project_duration
        else:
            lf[node] = min(ls[s] for s in successors)
        ls[node] = lf[node] - G.nodes[node]['duration']

    # 6. Calculate Float and Critical Path
    results = []
    for _, row in df.iterrows():
        tid = row['Task_ID']
        task_es = es[tid]
        task_ef = ef[tid]
        task_ls = ls[tid]
        task_lf = lf[tid]
        task_float = task_ls - task_es
        
        results.append({
            'Task_ID': tid,
            'Task_Name': row['Task_Name'],
            'Cost': row['Cost'],
            'Duration': row['Duration'],
            'Dependencies': row['Dependencies'],
            'ES': task_es,
            'EF': task_ef,
            'LS': task_ls,
            'LF': task_lf,
            'Float': task_float,
            'Critical': True if task_float == 0 else False
        })

    cpm_df = pd.DataFrame(results)
    return cpm_df, None, warnings
