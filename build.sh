#!/bin/bash

cd scripts || exit 1
python3 generate_datasets.py

cd ../mongodb || exit 1
python3 load_datasets.py
python3 execute_operations.py

cd ../neo4j || exit 1
python3 load_datasets.py
python3 execute_operations.py

read -p Press enter to continue..."
