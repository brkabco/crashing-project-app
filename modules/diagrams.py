import networkx as nx
import plotly.graph_objects as go
import pandas as pd

def draw_network_diagram(cpm_df):
    """
    Draw an interactive dependency graph using Plotly and NetworkX.
    """
    if len(cpm_df) > 150:
        return None, "Too many tasks to visualize (>150). Please select a smaller subset."

    G = nx.DiGraph()
    
    # Add nodes and edges
    for _, row in cpm_df.iterrows():
        node_id = row['Task_ID']
        G.add_node(node_id, 
                   duration=row['Duration'], 
                   float=row['Float'], 
                   critical=row['Critical'],
                   name=row['Task_Name'])
        
        # Parse predecessors
        preds = [p.strip() for p in str(row['Dependencies']).split(',') if p.strip()]
        for p in preds:
            if p in cpm_df['Task_ID'].values:
                G.add_edge(p, node_id)

    # Position nodes using spring layout or multipartite layout
    pos = nx.spring_layout(G, k=0.5, iterations=50)

    # Edge traces
    edge_x = []
    edge_y = []
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        line=dict(width=1, color='#888'),
        hoverinfo='none',
        mode='lines')

    # Node traces
    node_x = []
    node_y = []
    node_color = []
    node_text = []
    node_size = []

    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        
        is_critical = G.nodes[node]['critical']
        node_color.append('red' if is_critical else 'skyblue')
        node_size.append(25 if is_critical else 20)
        
        label = (f"ID: {node}<br>"
                 f"Dur: {G.nodes[node]['duration']}<br>"
                 f"Float: {G.nodes[node]['float']}<br>"
                 f"Name: {G.nodes[node]['name'][:30]}...")
        node_text.append(label)

    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode='markers+text',
        hoverinfo='text',
        text=[f"{n}" for n in G.nodes()],
        textposition="top center",
        marker=dict(
            showscale=False,
            color=node_color,
            size=node_size,
            line_width=2))

    node_trace.text = [f"<b>{n}</b><br>D:{G.nodes[n]['duration']} F:{G.nodes[n]['float']}" for n in G.nodes()]
    node_trace.hovertext = node_text

    fig = go.Figure(data=[edge_trace, node_trace],
                 layout=go.Layout(
                    title='Project Dependency Network',
                    titlefont_size=16,
                    showlegend=False,
                    hovermode='closest',
                    margin=dict(b=20,l=5,r=5,t=40),
                    annotations=[ dict(
                        showarrow=False,
                        text="Red nodes = Critical Path",
                        xref="paper", yref="paper",
                        x=0.005, y=-0.002 ) ],
                    xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                    yaxis=dict(showgrid=False, zeroline=False, showticklabels=False))
                )
    
    return fig, None
