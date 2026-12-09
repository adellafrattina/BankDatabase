#!/bin/bash
cd scripts || exit 1
docker compose up -d --wait
docker compose ps
echo
python3 generate_datasets.py
cd mongodb || exit 1
echo
echo "+-- MongoDB --+"
echo
python3 load_datasets.py
python3 execute_operations.py
cd .. || exit 1
cd neo4j || exit 1
echo
echo "+-- Neo4j --+"
echo
python3 load_datasets.py
python3 execute_operations.py
cd .. || exit 1
docker compose down
read -r -p "Press Enter to exit..."
