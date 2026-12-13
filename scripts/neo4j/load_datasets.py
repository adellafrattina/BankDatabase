import os
import sys
import time

from matplotlib import pyplot as plt
from matplotlib.ticker import FormatStrFormatter
from neo4j import GraphDatabase

import json

from load_utils import LoadUtils

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "bankdatabase"

INPUT_DIR = os.path.join(os.path.join("..", ".."), "datasets")
OUTPUT_DIR = os.path.join(os.path.join("..", ".."), "output", "neo4j")

LOAD_OPERATIONS = [
	"Load customers",
	"Load terminals",
	"Load transactions",
	"Create topology shortcuts",
	"Create quarterly stats",
]

def plot_load_comparison():

	results_file = os.path.join(
		OUTPUT_DIR,
		"load_op.json"
	)

	if os.path.exists(results_file):
		with open(results_file, "r", encoding="utf-8") as f:
			results = json.load(f)
	else:
		results = {}

	sizes = ["small", "medium", "big"]

	if not all(size in results for size in sizes):
		print("Waiting for loading data from all three datasets...")
		return
	
	plots_dir = os.path.join(OUTPUT_DIR, "time_plots")
	os.makedirs(plots_dir, exist_ok=True)

	for i, operation in enumerate(LOAD_OPERATIONS):
		times = [results[size][i] for size in sizes]

		plt.figure(figsize = (6, 4))
		bars = plt.bar(sizes, times)

		for bar in bars:
			height = bar.get_height()
			plt.text(
				bar.get_x() + bar.get_width() / 2,
				height,
				f"{height:.2f} s",
				ha = "center",
				va = "bottom",
				fontsize = 10,
				fontweight = "bold"
			)

		plt.ylim(top = max(times) * 1.10 if max(times) > 0 else 1)

		plt.title(f"{operation} Performance Comparison")
		plt.ylabel("Time (s)")
		plt.gca().yaxis.set_major_formatter(FormatStrFormatter("%.2f"))
		plt.grid(axis = "y", linestyle = "--", alpha = 0.6)
		plt.tight_layout()

		filepath = os.path.join(plots_dir, operation.replace(" ", "_").lower() + ".pdf")
		plt.savefig(filepath)
		plt.close()

		print(f"Saved load comparison: {filepath}")

def load_datasets(driver, size):

	start_time = time.time()
	print(f"+---------------- Loading {size} sized datasets ----------------+\n")

	db_name = f"bank-{size}"

	customers_path = os.path.join(os.path.join(INPUT_DIR, size), "customers.csv")
	terminals_path = os.path.join(os.path.join(INPUT_DIR, size), "terminals.csv")
	transactions_path = os.path.join(os.path.join(INPUT_DIR, size), "transactions.csv")

	with driver.session(database="system") as session:
		session.run(f"DROP DATABASE `{db_name}` IF EXISTS")
		session.run(f"CREATE DATABASE `{db_name}`")

	while True:
		with driver.session(database="system") as session:
			result = session.run(
				f"SHOW DATABASE `{db_name}` YIELD currentStatus RETURN currentStatus"
			)
			status = result.single()["currentStatus"]

		if status == "online":
			break
		time.sleep(0.5)

	print(f"Created '{db_name}' database\n")

	print(f"--- Creating constraints & indexes ---\n")
	LoadUtils.create_constraints_and_indexes(driver, database=db_name)

	print(f"--- Loading {size} sized datasets from disk ---\n")
	time_taken = []

	print("Warming up Neo4j...")
	LoadUtils.warmup(driver, database=db_name)

	tt = LoadUtils.load_customers(driver, customers_path, database=db_name)
	time_taken.append(tt)

	tt = LoadUtils.load_terminals(driver, terminals_path, database=db_name)
	time_taken.append(tt)

	tt = LoadUtils.load_transactions(driver, transactions_path, database=db_name)
	time_taken.append(tt)

	print(f"--- Building topology & precomputations ---\n")
	tt = LoadUtils.create_topology_shortcuts(driver, database=db_name)
	time_taken.append(tt)

	tt = LoadUtils.create_quarterly_stats(driver, database=db_name)
	time_taken.append(tt)

	print("All operations complete in {0:.2f}s\n".format(time.time() - start_time))

	operations = [
		"Load customers",
		"Load terminals",
		"Load transactions",
		"Create topology\nshortcuts",
		"Create quarterly\nstats"
	]

	colors = [
		"forestgreen",
		"royalblue",
		"firebrick",
		"darkorange",
		"mediumpurple"
	]

	plt.figure(figsize=(10, 6))

	bars = plt.bar(operations, time_taken, color=colors)
	for bar in bars:
		height = bar.get_height()
		plt.text(
			bar.get_x() + bar.get_width() / 2,
			height,
			f"{height:.2f} s",
			ha="center",
			va="bottom",
			fontsize=10,
			fontweight="bold"
		)

	plt.ylim(top=max(time_taken) * 1.15 if max(time_taken) > 0 else 1)

	plt.title(f"Loading Times ({size} dataset)")
	plt.xlabel("Operation")
	plt.ylabel("Time (s)")

	plt.gca().yaxis.set_major_formatter(FormatStrFormatter('%.2f'))
	plt.grid(axis="y", linestyle="--", alpha=0.6)
	plt.tight_layout()

	output_dir = os.path.join(OUTPUT_DIR, size)
	if not os.path.exists(output_dir):
		os.makedirs(output_dir)

	filepath = os.path.join(output_dir, f"load_datasets_plot.pdf")
	plt.savefig(filepath)
	plt.close()
	print(f"Plot saved to '{filepath}'\n")

	# Save time taken to disk
	performance_dir = os.path.join(OUTPUT_DIR)
	os.makedirs(performance_dir, exist_ok=True)

	results_file = os.path.join(
		performance_dir,
		"load_op.json"
	)

	if os.path.exists(results_file):
		with open(results_file, "r", encoding="utf-8") as f:
			results = json.load(f)
	else:
		results = {}

	results[size] = time_taken

	with open(results_file, "w", encoding="utf-8") as f:
		json.dump(results, f, indent=4)

if __name__ == "__main__":

	driver = None
	try:
		driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
		driver.verify_connectivity()

		sizes = ["small", "medium", "big"]
		if len(sys.argv) > 1:
			size = sys.argv[1]
			if size not in sizes:
				raise Exception("You must specify a valid dataset size { 'small', 'medium', 'big' }")
			else:
				load_datasets(driver, size)
		else:
			for s in sizes:
				load_datasets(driver, s)
			plot_load_comparison()
	except KeyboardInterrupt:
		print("\n--- Script aborted ---")
	except Exception as e:
		print("\n--- Exception occurred ---\n" + str(e) + "\n")
	finally:
		if driver is not None:
			driver.close()