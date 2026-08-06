import os
import time
import random

import numpy as np
import pandas as pd

# Output directory for CSV files
OUTPUT_DIR = os.path.join("..", "datasets")

# Utility class
class GenerateUtils:

	# Generate customers
	def __generate_customer_profiles_table(n_customers, random_state=0):

		np.random.seed(random_state)

		customer_id_properties = []

		# Generate customer properties from random distributions
		for customer_id in range(n_customers):

			x_customer_id = np.random.uniform(0,100)
			y_customer_id = np.random.uniform(0,100)

			mean_amount = np.random.uniform(5,100) # Arbitrary (but sensible) value
			std_amount = mean_amount/2 # Arbitrary (but sensible) value

			mean_nb_tx_per_day = np.random.uniform(0,4) # Arbitrary (but sensible) value

			customer_id_properties.append([customer_id,
										x_customer_id, y_customer_id,
										mean_amount, std_amount,
										mean_nb_tx_per_day])

		customer_profiles_table = pd.DataFrame(customer_id_properties, columns=['CUSTOMER_ID',
																		'x_customer_id', 'y_customer_id',
																		'mean_amount', 'std_amount',
																		'mean_nb_tx_per_day'])

		return customer_profiles_table

	# Generate terminals
	def __generate_terminal_profiles_table(n_terminals, random_state=0):

		np.random.seed(random_state)

		terminal_id_properties = []

		# Generate terminal properties from random distributions
		for terminal_id in range(n_terminals):

			x_terminal_id = np.random.uniform(0, 100)
			y_terminal_id = np.random.uniform(0, 100)

			terminal_id_properties.append([terminal_id,
										x_terminal_id, y_terminal_id])

		terminal_profiles_table = pd.DataFrame(terminal_id_properties, columns=['TERMINAL_ID',
																		'x_terminal_id', 'y_terminal_id'])

		return terminal_profiles_table

	# Get available terminals around customer
	def __get_list_terminals_within_radius(customer_profile, x_y_terminals, r):

		# Location (x,y) of customer as numpy array
		x_y_customer = customer_profile[['x_customer_id','y_customer_id']].values.astype(float)

		# Squared difference in coordinates between customer and terminal locations
		squared_diff_x_y = np.square(x_y_customer - x_y_terminals)

		# Sum along rows and compute suared root to get distance
		dist_x_y = np.sqrt(np.sum(squared_diff_x_y, axis=1))

		# Get the indices of terminals which are at a distance less than r
		available_terminals = list(np.where(dist_x_y<r)[0])

		# Return the list of terminal IDs
		return available_terminals

	# Generate transactions
	def __generate_transactions_table(customer_profile, start_date, nb_days):

		customer_transactions = []

		random.seed(int(customer_profile.CUSTOMER_ID))
		np.random.seed(int(customer_profile.CUSTOMER_ID))

		# For all days
		for day in range(nb_days):

			# Random number of transactions for that day
			nb_tx = np.random.poisson(customer_profile.mean_nb_tx_per_day)

			# If nb_tx positive, let us generate transactions
			if nb_tx > 0:

				for tx in range(nb_tx):

					# Time of transaction: Around noon, std 20000 seconds. This choice aims at simulating the fact that
					# most transactions occur during the day.
					time_tx = int(np.random.normal(86400 / 2, 20000))

					# If transaction time between 0 and 86400, let us keep it, otherwise, let us discard it
					if (time_tx > 0) and (time_tx < 86400):

						# Amount is drawn from a normal distribution
						amount = np.random.normal(customer_profile.mean_amount, customer_profile.std_amount)

						# If amount negative, draw from a uniform distribution
						if amount < 0:
							amount = np.random.uniform(0, customer_profile.mean_amount * 2)

						amount = np.round(amount, decimals=2)

						if len(customer_profile.available_terminals) > 0:

							terminal_id = random.choice(customer_profile.available_terminals)

							# Add the transaction
							customer_transactions.append([time_tx + day * 86400, day,
														customer_profile.CUSTOMER_ID,
														terminal_id, amount])

		customer_transactions = pd.DataFrame(customer_transactions, columns=['TX_TIME_SECONDS', 'TX_TIME_DAYS', 'CUSTOMER_ID', 'TERMINAL_ID', 'TX_AMOUNT'])

		if len(customer_transactions) > 0:
			customer_transactions['TX_DATETIME'] = pd.to_datetime(customer_transactions["TX_TIME_SECONDS"], unit='s', origin=start_date)
			customer_transactions=customer_transactions[['TX_DATETIME','CUSTOMER_ID', 'TERMINAL_ID', 'TX_AMOUNT','TX_TIME_SECONDS', 'TX_TIME_DAYS']]

		return customer_transactions

	# Generate all datasets
	def generate_datasets(n_customers = 5000, n_terminals = 10000, nb_days = 90, start_date = "2018-01-01", r = 5):

		# Generate customers
		start_time = time.time()
		print("Generating customers table...")
		customer_profiles_table = GenerateUtils.__generate_customer_profiles_table(n_customers, random_state = 0)
		print("Done in {0:.2}s\n".format(time.time() - start_time))

		# Generate terminals
		start_time = time.time()
		print("Generating terminals table...")
		terminal_profiles_table = GenerateUtils.__generate_terminal_profiles_table(n_terminals, random_state = 1)
		print("Done in {0:.2}s\n".format(time.time() - start_time))

		# Generate available terminals
		start_time = time.time()
		print("Associating available terminals to customers...")
		x_y_terminals = terminal_profiles_table[['x_terminal_id','y_terminal_id']].values.astype(float)
		customer_profiles_table['available_terminals'] = customer_profiles_table.apply(lambda x : GenerateUtils.__get_list_terminals_within_radius(x, x_y_terminals=x_y_terminals, r=r), axis=1)
		print("Done in {0:.2}s\n".format(time.time() - start_time))

		# Generate transactions
		start_time = time.time()
		print("Generating transactions table...")

		transactions_list = []

		for _, customer in customer_profiles_table.iterrows():
			customer_transactions = GenerateUtils.__generate_transactions_table(
				customer,
				start_date,
				nb_days=nb_days
			)

			transactions_list.append(customer_transactions)

		transactions_list = [
			df for df in transactions_list
			if not df.empty
		]

		transactions_df = pd.concat(
			transactions_list,
			ignore_index=True
		)

		print("Done in {0:.2}s\n".format(time.time() - start_time))

		# Sort transactions chronologically
		transactions_df = transactions_df.sort_values('TX_DATETIME')

		# Reset indices, starting from 0
		transactions_df.reset_index(inplace=True,drop=True)
		transactions_df.reset_index(inplace=True)

		# TRANSACTION_ID are the dataframe indices, starting from 0
		transactions_df.rename(columns = {'index':'TRANSACTION_ID'}, inplace = True)

		return (customer_profiles_table, terminal_profiles_table, transactions_df)

	# Add frauds
	def add_frauds(customer_profiles_table, terminal_profiles_table, transactions_df):

		# By default, all transactions are genuine
		transactions_df['TX_FRAUD'] = 0
		transactions_df['TX_FRAUD_SCENARIO'] = 0

		# Scenario 1
		start_time = time.time()
		print("Detecting frauds from scenario 1...")
		transactions_df.loc[transactions_df.TX_AMOUNT > 220, 'TX_FRAUD'] = 1
		transactions_df.loc[transactions_df.TX_AMOUNT > 220, 'TX_FRAUD_SCENARIO'] = 1
		nb_frauds_scenario_1 = transactions_df.TX_FRAUD.sum()
		print(f"Number of frauds from scenario 1: {nb_frauds_scenario_1}")
		print("Done in {0:.2}s\n".format(time.time() - start_time))

		# Scenario 2
		start_time = time.time()
		print("Detecting frauds from scenario 2...")
		for day in range(transactions_df.TX_TIME_DAYS.max()):

			compromised_terminals = terminal_profiles_table.TERMINAL_ID.sample(n = 2, random_state = day)

			compromised_transactions = transactions_df[(transactions_df.TX_TIME_DAYS >= day) &
														(transactions_df.TX_TIME_DAYS < day + 28) &
														(transactions_df.TERMINAL_ID.isin(compromised_terminals))]

			transactions_df.loc[compromised_transactions.index, 'TX_FRAUD'] = 1
			transactions_df.loc[compromised_transactions.index, 'TX_FRAUD_SCENARIO'] = 2

		nb_frauds_scenario_2 = transactions_df.TX_FRAUD.sum() - nb_frauds_scenario_1
		print(f"Number of frauds from scenario 2: {nb_frauds_scenario_2}")
		print("Done in {0:.2}s\n".format(time.time() - start_time))

		# Scenario 3
		start_time = time.time()
		print("Detecting frauds from scenario 3...")
		for day in range(transactions_df.TX_TIME_DAYS.max()):

			compromised_customers = customer_profiles_table.CUSTOMER_ID.sample(n = 3, random_state = day).values

			compromised_transactions=transactions_df[(transactions_df.TX_TIME_DAYS >= day) &
														(transactions_df.TX_TIME_DAYS < day + 14) &
														(transactions_df.CUSTOMER_ID.isin(compromised_customers))]

			nb_compromised_transactions = len(compromised_transactions)

			random.seed(day)
			index_fauds = random.sample(list(compromised_transactions.index.values), k = int(nb_compromised_transactions / 3))

			transactions_df.loc[index_fauds, 'TX_AMOUNT'] = transactions_df.loc[index_fauds, 'TX_AMOUNT'] * 5
			transactions_df.loc[index_fauds, 'TX_FRAUD'] = 1
			transactions_df.loc[index_fauds, 'TX_FRAUD_SCENARIO'] = 3

		nb_frauds_scenario_3 = transactions_df.TX_FRAUD.sum() - nb_frauds_scenario_2 - nb_frauds_scenario_1
		print(f"Number of frauds from scenario 3: {nb_frauds_scenario_3}")
		print("Done in {0:.2}s\n".format(time.time() - start_time))

		return transactions_df

	# Save customers table
	def save_customers_table(customer_profiles_table, download_subdir):

		start_time = time.time()

		dir = os.path.join(OUTPUT_DIR, download_subdir)
		if not os.path.exists(dir):
			os.makedirs(dir)
		customer_csv_path = os.path.join(dir, "customers.csv")
		print(f"Saving customers dataset into '{customer_csv_path}'...")

		# Prepare customer_profiles_table
		customer_profiles_cleaned = customer_profiles_table.copy()

		# Convert relevant columns to standard Python types to avoid np.int64/np.float64
		customer_profiles_cleaned['CUSTOMER_ID'] = customer_profiles_cleaned['CUSTOMER_ID'].astype(int)
		customer_profiles_cleaned['x_customer_id'] = customer_profiles_cleaned['x_customer_id'].astype(float)
		customer_profiles_cleaned['y_customer_id'] = customer_profiles_cleaned['y_customer_id'].astype(float)
		customer_profiles_cleaned['mean_amount'] = customer_profiles_cleaned['mean_amount'].astype(float)
		customer_profiles_cleaned['std_amount'] = customer_profiles_cleaned['std_amount'].astype(float)
		customer_profiles_cleaned['mean_nb_tx_per_day'] = customer_profiles_cleaned['mean_nb_tx_per_day'].astype(float)

		# Rename columns
		customer_profiles_cleaned.rename(columns={
			'CUSTOMER_ID': '_id',
			'x_customer_id': 'longitude',
			'y_customer_id': 'latitude'
		}, inplace=True)

		# Define a desired column order for the CSV
		desired_customer_cols = ['_id', 'longitude', 'latitude', 'mean_amount', 'std_amount',
								'mean_nb_tx_per_day']
		customer_profiles_cleaned = customer_profiles_cleaned[desired_customer_cols]

		customer_profiles_cleaned.to_csv(customer_csv_path, index=False)
		print("Done in {0:.2}s\n".format(time.time() - start_time))

	# Save terminals table
	def save_terminals_table(terminal_profiles_table, download_subdir):

		start_time = time.time()

		dir = os.path.join(OUTPUT_DIR, download_subdir)
		if not os.path.exists(dir):
			os.makedirs(dir)
		terminal_csv_path = os.path.join(dir, "terminals.csv")
		print(f"Saving terminals dataset into '{terminal_csv_path}'...")

		# Prepare terminal_profiles_table
		terminal_profiles_cleaned = terminal_profiles_table.copy()

		# Convert relevant columns to standard Python types
		terminal_profiles_cleaned['TERMINAL_ID'] = terminal_profiles_cleaned['TERMINAL_ID'].astype(int)
		terminal_profiles_cleaned['x_terminal_id'] = terminal_profiles_cleaned['x_terminal_id'].astype(float)
		terminal_profiles_cleaned['y_terminal_id'] = terminal_profiles_cleaned['y_terminal_id'].astype(float)

		# Rename columns to consistent snake_case
		terminal_profiles_cleaned.rename(columns={
			'TERMINAL_ID': '_id',
			'x_terminal_id': 'longitude',
			'y_terminal_id': 'latitude'
		}, inplace=True)

		# Define desired column order for the CSV
		desired_terminal_cols = ['_id', 'longitude', 'latitude']
		terminal_profiles_cleaned = terminal_profiles_cleaned[desired_terminal_cols]

		terminal_profiles_cleaned.to_csv(terminal_csv_path, index=False)
		print("Done in {0:.2}s\n".format(time.time() - start_time))

	# Save transactions table
	def save_transactions_table(transactions_df, download_subdir):

		start_time = time.time()

		dir = os.path.join(OUTPUT_DIR, download_subdir)
		if not os.path.exists(dir):
			os.makedirs(dir)
		transactions_csv_path = os.path.join(dir, "transactions.csv")
		print(f"Saving transactions dataset into '{transactions_csv_path}'...")

		# Prepare transactions_df
		transactions_cleaned = transactions_df.copy()

		# Convert relevant columns to standard Python types
		transactions_cleaned['TRANSACTION_ID'] = transactions_cleaned['TRANSACTION_ID'].astype(int)
		transactions_cleaned['CUSTOMER_ID'] = transactions_cleaned['CUSTOMER_ID'].astype(int)
		transactions_cleaned['TERMINAL_ID'] = transactions_cleaned['TERMINAL_ID'].astype(int)
		transactions_cleaned['TX_AMOUNT'] = transactions_cleaned['TX_AMOUNT'].astype(float)
		transactions_cleaned['TX_TIME_SECONDS'] = transactions_cleaned['TX_TIME_SECONDS'].astype(int)
		transactions_cleaned['TX_TIME_DAYS'] = transactions_cleaned['TX_TIME_DAYS'].astype(int)
		transactions_cleaned['TX_FRAUD'] = transactions_cleaned['TX_FRAUD'].astype(int)
		transactions_cleaned['TX_FRAUD_SCENARIO'] = transactions_cleaned['TX_FRAUD_SCENARIO'].astype(int)

		# Convert datetime objects to ISO 8601 string format, handling potential NaT values
		transactions_cleaned['TX_DATETIME'] = transactions_cleaned['TX_DATETIME'].apply(lambda x: x.isoformat() if pd.notna(x) else None)

		# Rename columns to consistent snake_case
		transactions_cleaned.rename(columns={
			'TRANSACTION_ID': '_id',
			'TX_DATETIME': 'date',
			'CUSTOMER_ID': 'customer_id',
			'TERMINAL_ID': 'terminal_id',
			'TX_AMOUNT': 'amount',
			'TX_TIME_SECONDS': 'time_seconds',
			'TX_TIME_DAYS': 'time_days',
			'TX_FRAUD': 'fraud',
			'TX_FRAUD_SCENARIO': 'fraud_scenario'
		}, inplace=True)

		# Define desired column order for the CSV
		desired_transaction_cols = ['date', 'customer_id', 'terminal_id', 'amount', 'fraud']
		transactions_cleaned = transactions_cleaned[desired_transaction_cols]

		transactions_cleaned.to_csv(transactions_csv_path, index=False)
		print("Done in {0:.2}s\n".format(time.time() - start_time))
