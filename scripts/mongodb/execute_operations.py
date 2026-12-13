import os
import sys
import time

from pymongo import MongoClient
from matplotlib import pyplot as plt
from matplotlib.ticker import FormatStrFormatter
import pandas as pd

from execute_utils import ExecuteUtils
from load_datasets import OUTPUT_DIR

FILE_NAME = "exec_op.csv"

# Execute operations
def execute_operations(client, size):

	start_time = time.time()
	print(f"+---------------- Executing operations on {size} sized datasets ----------------+\n")

	db = client[f"bank_{size}"]

	operations = [
		("operation_1", lambda: ExecuteUtils.operation1(db)),
		("operation_2", lambda: ExecuteUtils.operation2(db)),
		("operation_3", lambda: ExecuteUtils.operation3(db, 0)),
		("operation_4", lambda: ExecuteUtils.operation4(db)),
		("operation_5", lambda: ExecuteUtils.operation5(db)),
		("operation_6", lambda: ExecuteUtils.operation6(db))
	]

	operation_names = [
		"Operation 1",
		"Operation 2",
		"Operation 3",
		"Operation 4",
		"Operation 5",
		"Operation 6"
	]

	operations_time_taken = []
	i = 0
	for name, operation in operations:
		print(f"Executing {operation_names[i]}...")

		result, time_taken = operation()
		operations_time_taken.append(time_taken)

		print("Done in {0:.2}s\n".format(time_taken))
		ExecuteUtils.save_output(result, size, name)
		i += 1

		print("-----------------------------------------\n")

	colors = [
		"green",
		"blue",
		"red",
		"cyan",
		"orange",
		"purple"
	]

	plt.figure(figsize=(10, 6))

	bars = plt.bar(operation_names, operations_time_taken, color=colors)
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

	plt.ylim(top=max(operations_time_taken) * 1.10)

	plt.title(f"Execution Times ({size} dataset)")
	plt.ylabel("Time (s)")

	plt.gca().yaxis.set_major_formatter(FormatStrFormatter('%.2f'))

	plt.grid(axis="y", linestyle="--", alpha=0.6)

	plt.tight_layout()

	DIR = os.path.join(OUTPUT_DIR, size)
	if not os.path.exists(DIR):
		os.makedirs(DIR)
	filepath = os.path.join(DIR, f"execute_operations_plot.pdf")
	plt.savefig(filepath, dpi=300)
	plt.close()

	# Save time taken to disk
	filename = os.path.join(OUTPUT_DIR, FILE_NAME)
	if not os.path.exists(filename):
		df = pd.DataFrame(columns=operation_names)
		df.to_csv(filename, index=False)

	new_row = pd.DataFrame([{
		f"Operation {i + 1}": time
		for i, time in enumerate(operations_time_taken)
	}])

	new_row.to_csv(filename, mode="a", index=False, header=False)

	print("Done in {0:.2}s\n".format(time.time() - start_time))

def create_performance_plots():
	df = pd.read_csv(os.path.join(OUTPUT_DIR, FILE_NAME))
	sizes = ["small", "medium", "big"]
	for column in df.columns:

		plt.figure(figsize=(6, 4))

		bars = plt.bar(sizes, df[column])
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

		plt.ylim(top=max(df[column]) * 1.10)

		plt.title(f"{column} Performance Comparison")
		plt.ylabel("Time (s)")

		plt.gca().yaxis.set_major_formatter(FormatStrFormatter('%.2f'))

		plt.grid(axis="y", linestyle="--", alpha=0.6)

		plt.tight_layout()

		DIR = os.path.join(OUTPUT_DIR, "time-plots")
		if not os.path.exists(DIR):
			os.makedirs(DIR)
		plt.savefig(os.path.join(DIR, f"{column.replace(' ','_').lower()}.pdf"), dpi=300)

		plt.close()

if __name__ == "__main__":

	try:
		client = MongoClient("mongodb://localhost:27017/")
		sizes = ["small", "medium", "big"]
		if len(sys.argv) > 1:
			size = sys.argv[1]
			if (size not in sizes):
				raise Exception("You must specify a valid dataset size { 'small', 'medium', 'big' }")
			else:
				execute_operations(client, size)
		else:
			if os.path.exists(os.path.join(OUTPUT_DIR, FILE_NAME)):
				os.remove(os.path.join(OUTPUT_DIR, FILE_NAME))
			for s in sizes:
				execute_operations(client, s)
			create_performance_plots()

	except KeyboardInterrupt:
		print("\n--- Script aborted ---")
	except Exception as e:
		print("\n--- Exception occurred ---\n" + str(e) + "\n")
