import os
import sys
import time
import traceback
import json

from matplotlib import pyplot as plt
from matplotlib.ticker import FormatStrFormatter
from neo4j import GraphDatabase

from execute_utils import OUTPUT_DIR, ExecuteUtils

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "bankdatabase"


def plot_outliers_by_day(records, size, output_dir):
	if not records:
		return

	days = [r.get("Day", "") for r in records]
	proportions = [
		r.get("Outlier (%)", r.get("Outlier Proportion", 0) * 100)
		for r in records
	]
	outlier_counts = [r.get("Outlier Count", 0) for r in records]

	plt.figure(figsize=(10, 6))
	bars = plt.bar(days, proportions, color="purple", alpha=0.75, edgecolor="black")

	for bar, count in zip(bars, outlier_counts):
		height = bar.get_height()
		plt.text(
			bar.get_x() + bar.get_width() / 2,
			height,
			f"{height:.2f}%\n({count:,.0f} tx)",
			ha="center",
			va="bottom",
			fontsize=9,
			fontweight="bold",
		)

	max_height = max(proportions) if proportions else 100
	plt.ylim(top=max_height * 1.25 if max_height > 0 else 10)

	plt.title(
		f"Outliers Distribution by Day of Week ({size} dataset)",
		fontsize=12,
		fontweight="bold",
	)
	plt.xlabel("Day of Week")
	plt.ylabel("Outliers Proportion (%)")

	plt.gca().yaxis.set_major_formatter(FormatStrFormatter("%.2f%%"))
	plt.grid(axis="y", linestyle="--", alpha=0.6)
	plt.tight_layout()

	filepath = os.path.join(output_dir, f"outliers_by_day_{size}_plot.pdf")
	plt.savefig(filepath)
	plt.close()

	print(f"Saved outliers plot to '{filepath}'")

def save_performance_times(size, operation_times):
	performance_dir = os.path.join(OUTPUT_DIR, "time_plots")
	os.makedirs(performance_dir, exist_ok=True)

	results_file = os.path.join(
		performance_dir,
		"performance_times.json"
	)

	if os.path.exists(results_file):
		with open(results_file, "r", encoding="utf-8") as f:
			results = json.load(f)
	else:
		results = {}

	results[size] = operation_times

	with open(results_file, "w", encoding="utf-8") as f:
		json.dump(results, f, indent=4)

	return results

def plot_operations_comparison(results):
	sizes = ["small", "medium", "big"]

	if not all(size in results for size in sizes):
		print("Waiting for performance data from all three datasets...")
		return
	
	performance_dir = os.path.join(OUTPUT_DIR, "time_plots")
	os.makedirs(performance_dir, exist_ok=True)
	operations = [
		"Operation 1",
		"Operation 2",
		"Operation 3",
		"Operation 4",
		"Operation 5",
		"Operation 6",
	]

	for operation in operations:
		times_ms = [
			results[size][operation]
			for size in sizes
		]

		plt.figure(figsize=(8, 5))

		bars = plt.bar(
			sizes,
			times_ms,
			alpha = 0.8
		)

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
		
		max_time = max(times_ms) if times_ms else 0
		plt.ylim(top = max_time * 1.15 if max_time > 0 else 1)

		plt.title(
			f"{operation.capitalize()} performance comparison"
		)
		plt.xlabel("Dataset size")
		plt.ylabel("Execution time (s)")

		plt.gca().yaxis.set_major_formatter(
			FormatStrFormatter("%.2f")
		)

		plt.grid(axis = "y", linestyle = "--", alpha = 0.5)
		plt.tight_layout()

		filepath = os.path.join(
			performance_dir,
			f"{operation.replace(' ','_').lower()}.pdf"
		)

		plt.savefig(filepath)
		plt.close()

		print(f"Saved performance comparison: {filepath}")

def execute_operations(driver, size):

	start_time = time.time()
	print(
		f"+---------------- Executing operations on {size} sized datasets ----------------+\n"
	)

	database = f"bank-{size}"

	print("Warming up neo4j...")
	ExecuteUtils.warmup(driver, database)
	print("Warmup completed\n")

	output_dir = os.path.join(OUTPUT_DIR, size)
	os.makedirs(output_dir, exist_ok=True)

	operations = [
		("Operation 1", lambda: ExecuteUtils.operation1(driver, database)),
		("Operation 2", lambda: ExecuteUtils.operation2(driver, database)),
		("Operation 3", lambda: ExecuteUtils.operation3(driver, database, customer_id=0)),
		("Operation 4", lambda: ExecuteUtils.operation4(driver, database)),
		("Operation 5", lambda: ExecuteUtils.operation5(driver, database)),
		("Operation 6", lambda: ExecuteUtils.operation6(driver, database)),
	]

	operations_time_taken = []
	operation_times = {}
	for name, operation in operations:
		print(f"Executing {name}...")

		result, time_taken = operation()
		operations_time_taken.append(time_taken)
		operation_times[name] = time_taken

		filename = name.replace(' ','_').lower()

		print("Done in {0:.2f}ms\n".format(time_taken * 1000))
		ExecuteUtils.save_output(result, filename, output_dir)

		if name == "operation6" and result:
			plot_outliers_by_day(result, size, output_dir)

		print("-----------------------------------------\n")

	all_results = save_performance_times(size, operation_times)
	plot_operations_comparison(all_results)

	operation_names = [
		"Operation 1",
		"Operation 2",
		"Operation 3",
		"Operation 4",
		"Operation 5",
		"Operation 6",
	]

	colors = [
		"green",
		"blue",
		"red",
		"cyan",
		"orange",
		"purple",
	]

	operations_time_taken_s = [t for t in operations_time_taken]

	plt.figure(figsize=(10, 6))

	bars = plt.bar(operation_names, operations_time_taken_s, color=colors)
	for bar in bars:
		height = bar.get_height()

		plt.text(
			bar.get_x() + bar.get_width() / 2,
			height,
			f"{height:.2f} s",
			ha="center",
			va="bottom",
			fontsize=10,
			fontweight="bold",
		)

	plt.ylim(top=max(operations_time_taken_s) * 1.10 if operations_time_taken_s else 1)

	plt.title(f"Neo4j Execution Times ({size} dataset)")
	plt.xlabel("Operation")
	plt.ylabel("Execution time (s)")

	plt.gca().yaxis.set_major_formatter(FormatStrFormatter("%.2f"))
	plt.grid(axis="y", linestyle="--", alpha=0.6)

	plt.tight_layout()

	if not os.path.exists(OUTPUT_DIR):
		os.makedirs(OUTPUT_DIR, exist_ok=True)

	filepath = os.path.join(OUTPUT_DIR, f"execute_operations_plot.pdf")
	plt.savefig(filepath)
	plt.close()

	print("Done in {0:.2f}s\n".format(time.time() - start_time))


if __name__ == "__main__":

	try:
		driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

		sizes = ["small", "medium", "big"]

		if len(sys.argv) > 1:
			size = sys.argv[1]
			if size not in sizes:
				raise Exception(
					"You must specify a valid dataset size { 'small', 'medium', 'big' }"
				)
			else:
				execute_operations(driver, size)
		else:
			for s in sizes:
				execute_operations(driver, s)

		driver.close()

	except KeyboardInterrupt:
		print("\n--- Script aborted ---")
	except Exception as e:
		print("\n--- Exception occurred ---\n" + str(e) + "\n")
		traceback.print_exc()
		
		with open("error.log", "w", encoding="utf-8") as f:
			traceback.print_exc(file=f)
		print("Error details saved in file 'error.log'\n")

	finally:
		input("\nPress [ENTER] to close this window...")