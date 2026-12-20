#!/bin/bash
set -e
docker compose up -d --wait
docker compose ps
echo
python3 generate_datasets.py
cd mongodb
echo
echo "+-- MongoDB --+"
echo
python3 load_datasets.py
python3 execute_operations.py
cd ..
cd neo4j
echo
echo "+-- Neo4j --+"
echo
python3 load_datasets.py
python3 execute_operations.py
cd ..
python3 compare_models.py
docker compose down
read -p "Press Enter to exit..."
