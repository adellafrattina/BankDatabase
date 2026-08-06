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

	x = range(1, len(op1Times) + 1)

	plt.figure(figsize=(10, 6))

	plt.plot(x, op1Times, label="Operation 1", marker="o", color="green")
	plt.plot(x, op2Times, label="Operation 2", marker="s", color="blue")
	plt.plot(x, op3Times, label="Operation 3", marker="^", color="red")
	plt.gca().xaxis.set_major_locator(MaxNLocator(integer=True))
	plt.gca().yaxis.set_major_formatter(FormatStrFormatter('%.3f'))

	plt.title(f"Execution Times ({size} dataset)")
	plt.xlabel("Iteration")
	plt.ylabel("Execution time (s)")
	plt.grid(True)
	plt.legend()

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
