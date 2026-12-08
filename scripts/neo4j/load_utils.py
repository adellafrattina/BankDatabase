import csv
import time


class LoadUtils:

	@staticmethod
	def _read_csv(path):
		with open(path, newline="", encoding="utf-8") as f:
			reader = csv.DictReader(f)
			return list(reader)

	@staticmethod
	def _batches(rows, batch_size=1000):
		for i in range(0, len(rows), batch_size):
			yield rows[i:i + batch_size]

	@staticmethod
	def create_constraints_and_indexes(driver, database):
		constraints = [
			"CREATE CONSTRAINT IF NOT EXISTS FOR (c:Customer) REQUIRE c.customer_id IS UNIQUE",
			"CREATE CONSTRAINT IF NOT EXISTS FOR (t:Terminal) REQUIRE t.terminal_id IS UNIQUE",
			"CREATE CONSTRAINT IF NOT EXISTS FOR (tx:Transaction) REQUIRE tx.transaction_id IS UNIQUE",
			"CREATE CONSTRAINT IF NOT EXISTS FOR (qs:QuarterlyStats) REQUIRE qs.qs_id IS UNIQUE"
		]
		indexes = [
			"CREATE INDEX customer_tx_count_idx IF NOT EXISTS FOR (c:Customer) ON (c.total_tx_count)",
			"CREATE INDEX transaction_date_idx IF NOT EXISTS FOR (tx:Transaction) ON (tx.date)",
			"CREATE INDEX quarterly_stats_term_idx IF NOT EXISTS FOR (qs:QuarterlyStats) ON (qs.terminal_id)"
		]
		with driver.session(database=database) as session:
			for c in constraints:
				session.run(c)
			for idx in indexes:
				session.run(idx)

	@staticmethod
	def load_customers(driver, path, batch_size=1000, database="neo4j"):
		start_time = time.time()
		print(f"Reading '{path}'...")
		rows = LoadUtils._read_csv(path)

		query = """
		UNWIND $rows AS row
		CREATE (c:Customer {
			customer_id: toInteger(row._id),
			longitude: toFloat(row.longitude),
			latitude: toFloat(row.latitude),
			mean_amount: toFloat(row.mean_amount),
			std_amount: toFloat(row.std_amount),
			mean_nb_tx_per_day: toFloat(row.mean_nb_tx_per_day),
			total_tx_count: 0
		})
		"""

		print("Creating :Customer nodes...")
		timer_start = time.time()
		with driver.session(database=database) as session:
			for batch in LoadUtils._batches(rows, batch_size):
				session.run(query, rows=batch)
		timer_end = time.time() - timer_start

		print(f"Loaded {len(rows)} :Customer nodes")
		print("Done in {0:.2f}s\n".format(time.time() - start_time))
		return timer_end

	@staticmethod
	def load_terminals(driver, path, batch_size=1000, database="neo4j"):
		start_time = time.time()
		print(f"Reading '{path}'...")
		rows = LoadUtils._read_csv(path)

		query = """
		UNWIND $rows AS row
		CREATE (t:Terminal {
			terminal_id: toInteger(row._id),
			longitude: toFloat(row.longitude),
			latitude: toFloat(row.latitude)
		})
		"""

		print("Creating :Terminal nodes...")
		timer_start = time.time()
		with driver.session(database=database) as session:
			for batch in LoadUtils._batches(rows, batch_size):
				session.run(query, rows=batch)
		timer_end = time.time() - timer_start

		print(f"Loaded {len(rows)} :Terminal nodes")
		print("Done in {0:.2f}s\n".format(time.time() - start_time))
		return timer_end

	@staticmethod
	def load_transactions(driver, path, batch_size=1000, database="neo4j"):
		start_time = time.time()
		print(f"Reading '{path}'...")
		rows = LoadUtils._read_csv(path)

		for i, row in enumerate(rows):
			row["transaction_id"] = i

		query = """
		UNWIND $rows AS row

		MATCH (c:Customer {customer_id: toInteger(row.customer_id)})
		MATCH (t:Terminal {terminal_id: toInteger(row.terminal_id)})

		CREATE (tx:Transaction {
			transaction_id: row.transaction_id,
			date: localdatetime(row.date),
			amount: toFloat(row.amount),
			time_seconds: toInteger(row.time_seconds),
			time_days: toInteger(row.time_days),
			fraud: toInteger(row.fraud),
			fraud_scenario: toInteger(row.fraud_scenario)
		})

		CREATE (c)-[:MADE]->(tx)
		CREATE (tx)-[:AT]->(t)
		"""

		print("Creating :Transaction nodes and relationships (:MADE, :AT)...")
		timer_start = time.time()
		with driver.session(database=database) as session:
			for batch in LoadUtils._batches(rows, batch_size):
				session.run(query, rows=batch)
		timer_end = time.time() - timer_start

		print(f"Loaded {len(rows)} :Transaction nodes and connected edges.")
		print("Done in {0:.2f}s\n".format(time.time() - start_time))
		return timer_end

	@staticmethod
	def create_topology_shortcuts(driver, database="neo4j"):
		start_time = time.time()
		print("Building :USED_TERMINAL topology shortcut edges...")

		shortcut_query = """
		MATCH (c:Customer)-[:MADE]->(:Transaction)-[:AT]->(t:Terminal)
		WITH c, t, count(*) AS tx_count
		MERGE (c)-[r:USED_TERMINAL]->(t)
		SET r.count = tx_count
		"""

		count_query = """
		MATCH (c:Customer)
		OPTIONAL MATCH (c)-[:MADE]->(tx:Transaction)
		WITH c, count(tx) AS total
		SET c.total_tx_count = total
		"""

		timer_start = time.time()
		with driver.session(database=database) as session:
			session.run(shortcut_query)
			session.run(count_query)
		timer_end = time.time() - timer_start

		print("Shortcut edges and transaction counters updated successfully.")
		print("Done in {0:.2f}s\n".format(time.time() - start_time))
		return timer_end

	@staticmethod
	def create_quarterly_stats(driver, database="neo4j"):
		start_time = time.time()
		print("Pre-computing quarterly medians and linking consecutive quarters...")

		stats_query = """
		MATCH (tx:Transaction)-[:AT]->(t:Terminal)
		WITH t, tx.date.year AS y, tx.date.quarter AS q, percentileCont(tx.amount, 0.5) AS med
		MERGE (qs:QuarterlyStats {qs_id: toString(t.terminal_id) + '_' + toString(y) + '_Q' + toString(q)})
		SET qs.terminal_id = t.terminal_id, 
			qs.year = y, 
			qs.quarter = q, 
			qs.median_amount = med
		MERGE (t)-[:HAS_STATS]->(qs)
		"""

		link_quarters_query = """
		MATCH (curr:QuarterlyStats), (prev:QuarterlyStats)
		WHERE curr.terminal_id = prev.terminal_id
		  AND ((curr.quarter > 1 AND prev.quarter = curr.quarter - 1 AND curr.year = prev.year)
		   OR  (curr.quarter = 1 AND prev.quarter = 4 AND curr.year = prev.year + 1))
		MERGE (curr)-[:PREV_QUARTER]->(prev)
		"""

		timer_start = time.time()
		with driver.session(database=database) as session:
			session.run(stats_query)
			session.run(link_quarters_query)
		timer_end = time.time() - timer_start

		print("QuarterlyStats nodes created and linked.")
		print("Done in {0:.2f}s\n".format(time.time() - start_time))
		return timer_end