import os

import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter
import pandas as pd
import numpy as np

OUTPUT_DIR = os.path.join(os.path.join("..", "output"), "compare-plots")
OUTPUT_DIR_MONGODB = os.path.join(os.path.join("..", "output"), "mongodb")
OUTPUT_DIR_NEO4J = os.path.join(os.path.join("..", "output"), "neo4j")

def load_mongodb():
	df_load = pd.read_csv(os.path.join(OUTPUT_DIR_MONGODB, "load_op.csv")).T
	df_exec = pd.read_csv(os.path.join(OUTPUT_DIR_MONGODB, "exec_op.csv")).T
	return df_load[2].tolist(), df_exec[2].tolist()

def load_neo4j():
	df_load = pd.read_json(os.path.join(OUTPUT_DIR_NEO4J, "load_op.json"))
	df_exec = pd.read_json(os.path.join(OUTPUT_DIR_NEO4J, "exec_op.json"))
	return df_load["big"].tolist(), df_exec["big"].tolist()

def plot(filename, operation_names, m_op, n_op):
	num_operations = len(operation_names)

	ncols = 2
	nrows = (num_operations + ncols - 1) // ncols

	fig, axes = plt.subplots(
		nrows,
		ncols,
		figsize=(12, 4 * nrows)
	)

	axes = np.array(axes).flatten()

	for i in range(num_operations):
		ax = axes[i]

		color = "#4C72B0" if m_op[i] < n_op[i] else "#C44E52"
		bars = ax.bar(
			["MongoDB", "Neo4j"],
			[m_op[i], n_op[i]],
			color=color
		)

		for bar in bars:
			height = bar.get_height()

			ax.text(
				bar.get_x() + bar.get_width() / 2,
				height,
				f"{height:.2f} s",
				ha="center",
				va="bottom",
				fontsize=10,
				fontweight="bold"
			)

		ax.set_ylim(top=max(m_op[i], n_op[i]) * 1.10)

		ax.set_title(f"{operation_names[i]} Performance Comparison")
		ax.set_ylabel("Time (s)")

		ax.yaxis.set_major_formatter(
			FormatStrFormatter('%.2f')
		)

		ax.grid(axis="y", linestyle="--", alpha=0.6)

	for i in range(num_operations, len(axes)):
		fig.delaxes(axes[i])

	plt.tight_layout()

	os.makedirs(OUTPUT_DIR, exist_ok=True)

	plt.savefig(
		os.path.join(OUTPUT_DIR, f"{filename}.pdf"),
		format="pdf",
		bbox_inches="tight"
	)

	plt.close(fig)

if __name__ == "__main__":
	try:
		m_load_op, m_exec_op = load_mongodb()
		n_load_op, n_exec_op = load_neo4j()
		load_op_names = [
			"Load customers",
			"Load terminals",
			"Load transactions",
			"Create neighbors / Create topology shortcuts",
			"Create terminal quarter stats / Create quarterly stats"
		]
		exec_op_names = [
			"Operation 1",
			"Operation 2",
			"Operation 3",
			"Operation 4",
			"Operation 5",
			"Operation 6"
		]
		plot("load_performance_comparison", load_op_names, m_load_op, n_load_op)
		plot("exec_performance_comparison", exec_op_names, m_exec_op, n_exec_op)
	except KeyboardInterrupt:
		print("\n--- Script aborted ---")
