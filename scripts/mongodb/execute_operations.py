import os
import sys
import time

from pymongo import MongoClient
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator
from matplotlib.ticker import FormatStrFormatter

from execute_utils import ExecuteUtils
from execute_utils import OUTPUT_DIR

DEFAULT_ITERATIONS = 16

# Execute operations
def execute_operations(client, size, iterations):

	start_time = time.time()
	print(f"+---------------- Executing operations on {size} sized datasets ----------------+\n")

	db = client[f"bank_{size}"]

	print("Executing operation 1...")
	result, time_taken = ExecuteUtils.operation1(db)
	print("Done in {0:.2}s\n".format(time_taken))
	ExecuteUtils.save_output(result, "operation1")
	print("-----------------------------------------\n")
	print("Executing operation 2...")
	result, time_taken = ExecuteUtils.operation2(db)
	print("Done in {0:.2}s\n".format(time_taken))
	ExecuteUtils.save_output(result, "operation2")
	print("-----------------------------------------\n")
	print("Executing operation 3...")
	result, time_taken = ExecuteUtils.operation3(db, 0)
	print("Done in {0:.2}s\n".format(time_taken))
	ExecuteUtils.save_output(result, "operation3")

	start_time_perf = time.time()
	print(f"Measuring average performance with {iterations} iterations...")

	op1Times = []
	op2Times = []
	op3Times = []
	for i in range(iterations):
		result, time_taken = ExecuteUtils.operation1(db)
		op1Times.append(time_taken)
		result, time_taken = ExecuteUtils.operation2(db)
		op2Times.append(time_taken)
		result, time_taken = ExecuteUtils.operation3(db, 0)
		op3Times.append(time_taken)

	op1Avg = sum(op1Times) / len(op1Times)
	op2Avg = sum(op2Times) / len(op2Times)
	op3Avg = sum(op3Times) / len(op3Times)

	operations = [
		"Operation 1",
		"Operation 2",
		"Operation 3"
	]

	colors = [
		"green",
		"blue",
		"red"
	]

	plt.figure(figsize=(10, 6))

	time_taken = [op1Avg, op2Avg, op3Avg]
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

	plt.title(f"Execution Times ({size} dataset)")
	plt.xlabel("Operation")
	plt.ylabel("Execution time (s)")

	plt.gca().yaxis.set_major_formatter(FormatStrFormatter('%.2f'))

	plt.grid(axis="y", linestyle="--", alpha=0.6)

	plt.tight_layout()

	if not os.path.exists(OUTPUT_DIR):
		os.makedirs(OUTPUT_DIR)
	filepath = os.path.join(OUTPUT_DIR, f"execute_{size}_datasets_plot.png")
	plt.savefig(filepath, dpi=300)
	plt.close()

	print("Done in {0:.2}s\n".format(time.time() - start_time_perf))

	print("Done in {0:.2}s\n".format(time.time() - start_time))

if __name__ == "__main__":

	try:
		client = MongoClient("mongodb://localhost:27017/")
		sizes = ["small", "medium", "big"]
		if len(sys.argv) > 2:
			if sys.argv[1] not in sizes:
				raise Exception("You must specify a valid dataset size { 'small', 'medium', 'big' }")
			else:
				size = sys.argv[1]

			if not sys.argv[2].isnumeric() or int(sys.argv[2]) <= 0:
				raise Exception("You must specify a valid number of iterations (greater than 0)")
			else:
				repeat = int(sys.argv[2])

			execute_operations(client, size, repeat)

		elif len(sys.argv) > 1:
			if sys.argv[1] in sizes:
				size = sys.argv[1]
				execute_operations(client, size, DEFAULT_ITERATIONS)
			else:
				if not sys.argv[1].isnumeric() or int(sys.argv[1]) <= 0:
					raise Exception("You must specify a valid dataset size ('small', 'medium', 'big') or a valid number of iterations (greater than 0)")
				else:
					repeat = int(sys.argv[1])
					for s in sizes:
						execute_operations(client, s, repeat)

		else:
			for s in sizes:
				execute_operations(client, s, DEFAULT_ITERATIONS)

	except KeyboardInterrupt:
		print("\n--- Script aborted ---")
	except Exception as e:
		print("\n--- Exception occurred ---\n" + str(e) + "\n")
