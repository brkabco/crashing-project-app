import streamlit as st
import pandas as pd

def download_button(df, filename, label):
    """
    Generate a download button for a dataframe.
    """
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button(
        label=label,
        data=csv,
        file_name=filename,
        mime='text/csv',
    )
