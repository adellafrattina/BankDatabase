@echo off
cd scripts
python generate_datasets.py
cd mongodb
python load_datasets.py
python execute_operations.py
cd ..
cd neo4j
python load_datasets.py
python execute_operations.py
pause
