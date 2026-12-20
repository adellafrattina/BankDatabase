@echo off
docker compose up -d --wait
docker compose ps
echo.
python generate_datasets.py
cd mongodb
echo.
echo +-- MongoDB --+
echo.
python load_datasets.py
python execute_operations.py
cd ..
cd neo4j
echo.
echo +-- Neo4j--+
echo.
python load_datasets.py
python execute_operations.py
cd ..
python compare_models.py
docker compose down
pause
