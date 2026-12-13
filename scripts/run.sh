#!/bin/bash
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
python3 compare_models.py
cd .. || exit 1
docker compose down
read -p "Press ENTER to exit..."
