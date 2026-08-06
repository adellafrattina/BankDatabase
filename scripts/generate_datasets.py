import sys
import time

from generate_utils import GenerateUtils

def generate_dataset_files(size, nb_days):

	# Generate datasets
	start_time = time.time()
	print(f"+---------------- Generating {size} sized datasets ----------------+\n")
	print("--- Generation and Association ---\n")
	(customer_profiles_table, terminal_profiles_table, transactions_df)=\
		GenerateUtils.generate_datasets(n_customers = 5000,
						n_terminals = 10000,
						nb_days = nb_days,
						start_date = "2018-01-01",
						r=5)
	print("--- Detecting fraud scenarios inside transactions ---\n")
	transactions_df = GenerateUtils.add_frauds(customer_profiles_table, terminal_profiles_table, transactions_df)
	print(f"--- Saving {size} sized datasets to disk ---\n")
	GenerateUtils.save_customers_table(customer_profiles_table, size)
	GenerateUtils.save_terminals_table(terminal_profiles_table, size)
	GenerateUtils.save_transactions_table(transactions_df,      size)
	print("Done in {0:.2}s\n".format(time.time() - start_time))

if __name__ == "__main__":

	sizes = {
		"small": 150,
		"medium": 365,
		"big": 1095
	}

	try:
		if len(sys.argv) > 1:
			size = sys.argv[1]
			if (size not in sizes):
				raise Exception("You must specify a valid dataset size { 'small', 'medium', 'big' }")
			else:
				generate_dataset_files(size, sizes[size])
		else:
			for size in sizes:
				generate_dataset_files(size, sizes[size])
	except KeyboardInterrupt:
		print("\n--- Script aborted ---")
