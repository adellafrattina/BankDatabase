import os
import sys
import time

from pymongo import MongoClient
from matplotlib import pyplot as plt
from matplotlib.ticker import FormatStrFormatter

import pandas as pd

from load_utils import LoadUtils

FILE_NAME = "load_op.csv"
INPUT_DIR = os.path.join(os.path.join("..", ".."), "datasets")
OUTPUT_DIR = os.path.join(os.path.join("..", ".."), os.path.join("output", "mongodb"))

# Loading datasets
def load_datasets(client, size):

	start_time = time.time()
	print(f"+---------------- Loading {size} sized datasets ----------------+\n")

	customers_path = os.path.join(os.path.join(INPUT_DIR, size), "customers.csv")
	terminals_path = os.path.join(os.path.join(INPUT_DIR, size), "terminals.csv")
	transactions_path = os.path.join(os.path.join(INPUT_DIR, size), "transactions.csv")

	client.drop_database(f"bank_{size}")
	db = client[f"bank_{size}"]
	print(f"Created 'bank_{size}' database\n")

	print(f"--- Loading {size} sized datasets from disk ---\n")
	time_taken = []
	tt = LoadUtils.load_customers(db, customers_path)
	time_taken.append(tt)
	tt = LoadUtils.load_terminals(db, terminals_path)
	time_taken.append(tt)
	tt = LoadUtils.load_transactions(db, transactions_path)
	time_taken.append(tt)
	print(f"--- Creating required collections ---\n")
	tt = LoadUtils.create_neighbors(db)
	time_taken.append(tt)
	tt = LoadUtils.create_terminal_quarter_stats(db)
	time_taken.append(tt)
	print("Done in {0:.2}s\n".format(time.time() - start_time))

	operations = [
		"Load customers",
		"Load terminals",
		"Load transactions",
		"Create neighbors",
		"Create terminal\nquarter stats"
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

	plt.ylim(top=max(time_taken) * 1.10)

	plt.title(f"Loading Times ({size} dataset)")
	plt.ylabel("Time (s)")

	plt.gca().yaxis.set_major_formatter(FormatStrFormatter('%.2f'))

	plt.grid(axis="y", linestyle="--", alpha=0.6)

	plt.tight_layout()

	DIR = os.path.join(OUTPUT_DIR, size)
	if not os.path.exists(DIR):
		os.makedirs(DIR)
	filepath = os.path.join(DIR, f"load_datasets_plot.pdf")
	plt.savefig(filepath, dpi=300)
	plt.close()

	# Save time taken to disk
	filename = os.path.join(OUTPUT_DIR, FILE_NAME)
	if not os.path.exists(filename):
		df = pd.DataFrame(columns=operations)
		df.to_csv(filename, index=False)

	new_row = pd.DataFrame([{
		f"Operation {i + 1}": time
		for i, time in enumerate(time_taken)
	}])

	new_row.to_csv(filename, mode="a", index=False, header=False)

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
		plt.savefig(os.path.join(DIR, f"{column.replace(' ','_').replace("\n", "_").lower()}.pdf"), dpi=300)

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
				load_datasets(client, size)
		else:
			for s in sizes:
				load_datasets(client, s)
			create_performance_plots()
	except KeyboardInterrupt:
		print("\n--- Script aborted ---")
	except Exception as e:
		print("\n--- Exception occurred ---\n" + str(e) + "\n")
