# Crashing Project Optimizer

## Purpose
The Crashing Project Optimizer is a Streamlit application designed to help project managers analyze their project schedules using the Critical Path Method (CPM) and optimize them through project crashing. It identifies the critical path and suggests duration reductions (crashing) for tasks to meet a target duration while minimizing additional costs.

## How to Install
1. Ensure you have Python installed (3.8+ recommended).
2. Clone or download this repository.
3. Open a terminal/command prompt in the project directory.
4. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## How to Run
Run the Streamlit application using:
```bash
streamlit run app.py
```

## Required Dataset Format
The application expects a CSV file (`data/standardised_project_tasks.csv`) with the following columns:
- **Task_ID**: Unique identifier for the task.
- **Task_Name**: Description of the task.
- **Cost**: The normal cost of the task.
- **Duration**: The normal duration of the task in days.
- **Dependencies**: Comma-separated list of predecessor `Task_ID`s.

## Critical Path Method (CPM) Logic
- **Early Start (ES)**: The earliest a task can start, based on its predecessors' Early Finish.
- **Early Finish (EF)**: ES + Duration.
- **Late Finish (LF)**: The latest a task can finish without delaying the project.
- **Late Start (LS)**: LF - Duration.
- **Float**: LS - ES (the amount of time a task can be delayed without affecting the project completion date).
- **Critical Tasks**: Tasks where Float is 0.

## Crashing Optimization Logic
Project crashing involves reducing task durations by allocating more resources, which increases costs.
Since the dataset lacks specific crashing data, the following defaults are used:
- **Min_Duration**: `max(1, floor(Duration * 0.6))`
- **Crash_Cost_Per_Day**: `Cost * 0.08`
- **Max_Crash_Days**: `Duration - Min_Duration`

The optimization algorithm iteratively crashes the critical task with the lowest crash cost per day until the target duration is reached or the budget is exceeded.

## Limitations
- **Estimated Crashing Data**: In the absence of real crashing data, `Min_Duration` and `Crash_Cost_Per_Day` are estimated. Users can edit these in the app.
- **Visualization Scaling**: Networks with more than 150 tasks will not be rendered to maintain performance.
- **Large Datasets**: The app defaults to analyzing the first 100 tasks for performance, but this can be adjusted.
