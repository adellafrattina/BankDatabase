# BankDatabase
Creation of a NoSQL Database for Credit Card Fraud Detection

## Download
To download this repository, run the following command: `git clone https://github.com/adellafrattina/BankDatabase.git BankDatabase`

---

## Dataset Generation

Run the following commands from the `scripts/` directory:

- `python generate_datasets.py`  
  Generates all dataset groups.
- `python generate_datasets.py <size>`  
  Generates only the specified dataset group, where `<size>` can be `small`, `medium`, or `big`.

## Dataset Loading

Run the following commands from either the `scripts/mongodb/` or `scripts/neo4j/` directory, depending on the selected database model:

- `python load_datasets.py`  
  Loads all dataset groups into the database.
- `python load_datasets.py <size>`  
  Loads only the specified dataset group, where `<size>` can be `small`, `medium`, or `big`.

## Workload Execution

Run the following commands from the same directory used for loading the datasets:

- `python execute_operations.py`  
  Executes the workload on all dataset groups.
- `python execute_operations.py <size>`  
  Executes the workload only on the specified dataset group, where `<size>` can be `small`, `medium`, or `big`.

## Dataset Structure

The datasets are stored in the `datasets/<size>/` directory, where `<size>` can be `small`, `medium`, or `big`.

The loading and execution scripts automatically use the files contained in the corresponding directory.

## Automated Build

Alternatively, the entire build process can be executed using one of the provided scripts:

### Windows

```bash
build.bat
```

### Linux/macOS

```bash
./build.sh
```

These scripts automatically:

1. Generate all dataset groups.
2. Load them into all supported NoSQL database models.
3. Execute the workload on each dataset.

---

## Requirements

### Python

Before running the project, make sure you have the following installed:

- Python **3.10** or above
- `pandas` **2.3.2** or above
- `matplotlib` **3.10.5** or above
- `pymongo` **4.17.0** or above
- `neo4j` **6.2.0** or above

You can install the required Python packages with:

```bash
pip install -r requirements.txt
```

### MongoDB

You have to install **MongoDB Community Server 9.0.9** and create a new connection with the following URI: `mongodb://localhost:27017`.

### Neo4j

You have to install **Neo4j Desktop 2.2.1**, create a local instance and connect to it before running the build scripts. The only requirement is the instance password that must be `bankdatabase`.
