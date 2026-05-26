# FastBox Mystery Delivery System

This project is a Python solution for the FastBox delivery simulation assignment. It reads delivery data from a JSON file, assigns packages to delivery agents, simulates delivery routes, and writes a summary report.

## Files

- `delivery_system.py` - main program
- `base_case.json` - sample input data
- `report.json` - report generated test case
- `Python Assignment(Delivery System Test Cases)/` - provided test inputs
- `test_reports/` - generated reports for the test cases

## Requirements

Python 3 is required. The program uses only the Python standard library, so no extra packages need to be installed.

## How to Run

Run the base case:

```powershell
python delivery_system.py base_case.json report.json
```

Run any test case:

```powershell
python delivery_system.py "Python Assignment(Delivery System Test Cases)\test_case_1.json" test_reports\report_test_case_1.json
```

If no arguments are provided, the program defaults to:

```powershell
python delivery_system.py
```

That reads `base_case.json` and writes `report.json`.

## What the Program Does

1. Manually parses the JSON input using the custom `JsonParser` class.
2. Normalizes warehouses, agents, packages, and optional mid-day agents into one consistent internal format.
3. Assigns each package to the nearest active agent based on Euclidean distance from the agent's starting location to the package warehouse.
4. Simulates delivery distance from the agent's current position to the warehouse, then from the warehouse to the destination.
5. Builds a report showing packages delivered, total distance, average distance per package, and the best agent.
6. Saves the report as JSON.

## Input Format

The program supports both input styles used in the assignment files.

Dictionary style:

```json
{
  "warehouses": {
    "W1": [0, 0],
    "W2": [50, 75]
  },
  "agents": {
    "A1": [5, 5],
    "A2": [60, 60]
  },
  "packages": [
    {"id": "P1", "warehouse": "W1", "destination": [30, 40]}
  ]
}
```

List style:

```json
{
  "warehouses": [
    {"id": "W1", "location": [0, 0]}
  ],
  "agents": [
    {"id": "A1", "location": [5, 5]}
  ],
  "packages": [
    {"id": "P1", "warehouse_id": "W1", "destination": [30, 40]}
  ]
}
```

## Output Format

The generated report looks like this:

```json
{
  "A1": {
    "packages_delivered": 2,
    "total_distance": 121.21,
    "efficiency": 60.60
  },
  "A2": {
    "packages_delivered": 2,
    "total_distance": 79.21,
    "efficiency": 39.60
  },
  "best_agent": "A2"
}
```

`efficiency` means average distance traveled per delivered package:

```text
efficiency = total_distance / packages_delivered
```

The best agent is the agent with the lowest efficiency value among agents who delivered at least one package.

## Bonus: Mid-Day Agent Joining

The solution supports an optional `new_agents` field. This allows a new delivery agent to join after a certain number of packages have already been processed.

Example:

```json
{
  "warehouses": {
    "W1": [0, 0],
    "W2": [100, 100]
  },
  "agents": {
    "A1": [0, 0]
  },
  "new_agents": [
    {
      "id": "A2",
      "location": [100, 100],
      "join_after_packages": 1
    }
  ],
  "packages": [
    {"id": "P1", "warehouse": "W1", "destination": [10, 0]},
    {"id": "P2", "warehouse": "W2", "destination": [110, 100]}
  ]
}
```

In this example, `A2` becomes available after one package has been delivered. After joining, the new agent can be selected for future package assignments.

## Distance and Assignment Rules

Distance is calculated with the Euclidean formula:

```text
sqrt((x2 - x1)^2 + (y2 - y1)^2)
```

Package assignment uses the nearest active agent to the package warehouse. If two agents are the same distance from the warehouse, the alphabetically smaller agent id is chosen to keep results stable.

## Verification

The program has been run successfully with:

```powershell
python -m py_compile delivery_system.py
python delivery_system.py base_case.json report.json
```

All provided test cases have also been run, and their generated reports are stored in `test_reports/`.
