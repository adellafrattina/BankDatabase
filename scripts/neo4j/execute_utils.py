import json
import os
import time

OUTPUT_DIR = os.path.join("..", "..", "output", "neo4j")


class ExecuteUtils:

	@staticmethod
	def operation1(driver, database):
		"""
		For each customer M, identify all customers N who have made transactions at at least four of
		the same terminals as M, and whose total transaction count differs by no more than two
		compared to M. Return the names of M and N, the number of shared terminals, and their
		respective transaction counts.
		"""
		query = """
		MATCH (m:Customer)-[:USED_TERMINAL]->(t:Terminal)<-[:USED_TERMINAL]-(n:Customer)
		WHERE m.customer_id < n.customer_id 
		AND abs(m.total_tx_count - n.total_tx_count) <= 2
		WITH m, n, count(t) AS shared_terminals
		WHERE shared_terminals >= 4

		RETURN 
		m.customer_id AS customer_m,
		n.customer_id AS customer_n,
		shared_terminals,
		m.total_tx_count AS customer_m_total_tx,
		n.total_tx_count AS customer_n_total_tx
		ORDER BY customer_m, shared_terminals DESC;
		"""

		with driver.session(database=database) as session:
			result = session.run(query)
			records = [record.data() for record in result]
			summary = result.consume()
			print("result_available_after (ms):", summary.result_available_after)
			print("result_consumed_after (ms):", summary.result_consumed_after)
			print("row count:", len(records))

		return records, summary.result_available_after / 1000

	@staticmethod
	def operation2(driver, database):
		"""
		For every terminal, list transactions from the current quarter that are more than 30% higher
		than the median transaction value for that terminal in the previous quarter. Mark these as
		“potential outliers”.
		"""
		query = """
		MATCH (t:Terminal)-[:HAS_STATS]->(curr_qs:QuarterlyStats)-[:PREV_QUARTER]->(prev_qs:QuarterlyStats)

		MATCH (tx:Transaction)-[:AT]->(t)
		WHERE tx.date.year = curr_qs.year 
		AND tx.date.quarter = curr_qs.quarter
		AND tx.amount > (prev_qs.median_amount * 1.30)

		SET tx.terminal_id = t.terminal_id,
			tx.latitude = t.latitude,
			tx.longitude = t.longitude,
			tx.prev_quarter_median = prev_qs.median_amount,
			tx.is_outlier = true

		RETURN count(tx) AS updated_transactions_count;
		"""

		with driver.session(database=database) as session:
			result = session.run(query)
			records = [record.data() for record in result]
			summary = result.consume()

		return records, summary.result_available_after / 1000

	@staticmethod
	def operation3(driver, database, customer_id=0):
		"""
		Given a user u, determine the “co-customer network CNk of degree k” (CCN3).
		"""
		query = """
		MATCH (u1:Customer {customer_id: $customer_id})-[:USED_TERMINAL]->(:Terminal)<-[:USED_TERMINAL]-(u2:Customer)
		WHERE u1 <> u2
		MATCH (u2)-[:USED_TERMINAL]->(:Terminal)<-[:USED_TERMINAL]-(u3:Customer)
		WHERE u3 <> u1 AND u3 <> u2
		WITH DISTINCT u1, u3.customer_id AS u3_id
		ORDER BY u3_id ASC
		WITH u1, collect(u3_id) AS ccn3_list
		RETURN u1.customer_id AS user,
			   size(ccn3_list) AS ccn3_count,
			   ccn3_list AS ccn3
		"""

		with driver.session(database=database) as session:
			result = session.run(query, customer_id=customer_id)
			records = [record.data() for record in result]
			summary = result.consume()

		return records, summary.result_available_after / 1000

	@staticmethod
	def operation4(driver, database, batch_size=10000):

		extend_tx_query = """
		MATCH (tx:Transaction)
		WHERE tx.payment_method IS NULL
		WITH tx LIMIT $batch_size
		WITH tx, 
			['credit card', 'mobile payment', 'paypal'] AS methods,
			toInteger(tx.transaction_id) AS nid
		SET tx.payment_method = methods[abs(nid * 31 + 7) % 3],
			tx.promotional_offer = (abs(nid * 17 + 13) % 2) = 0,
			tx.rating = 1 + (abs(nid * 13 + 19) % 4)
		RETURN count(tx) AS updated_count
		"""

		total_server_time = 0.0
		with driver.session(database=database) as session:
			while True:
				res = session.run(extend_tx_query, batch_size=batch_size)
				count = res.single()["updated_count"]
				summary = res.consume()
				total_server_time += summary.result_available_after / 1000
				if count == 0:
					break

		return {"status": "success"}, total_server_time

	@staticmethod
	def operation5(driver, database):
		avg_sat_query = """
		MATCH (c:Customer)-[:MADE]->(tx:Transaction)
		WHERE tx.rating IS NOT NULL
		WITH c, avg(tx.rating) AS avg_sat
		SET c.avg_satisfaction = avg_sat
		"""

		collaborators_query = """
		MATCH (c1:Customer)-[r1:USED_TERMINAL]->(t:Terminal)<-[r2:USED_TERMINAL]-(c2:Customer)
		WHERE c1.customer_id < c2.customer_id
		AND r1.count >= 5 
		AND r2.count >= 5
		AND abs(c1.avg_satisfaction - c2.avg_satisfaction) <= 0.5
		WITH c1, c2, collect(t.terminal_id) AS shared_terminals
		MERGE (c1)-[r1_col:FREQUENT_COLLABORATOR]->(c2)
		MERGE (c2)-[r2_col:FREQUENT_COLLABORATOR]->(c1)
		SET r1_col.shared_terminals = shared_terminals,
			r2_col.shared_terminals = shared_terminals
		RETURN count(DISTINCT c1) AS matched_pairs
		"""

		with driver.session(database=database) as session:
			res1 = session.run(avg_sat_query)
			summary1 = res1.consume()

			res2 = session.run(collaborators_query)
			matched_pairs = res2.single()["matched_pairs"]
			summary2 = res2.consume()

		total_server_time = (
			summary1.result_available_after + summary2.result_available_after
		) / 1000

		return matched_pairs, total_server_time

	@classmethod
	def extend_database(cls, driver, database):
		tx_count, time4 = cls.operation4(driver, database)
		pairs_count, time5 = cls.operation5(driver, database)
		return {"updated_transactions": tx_count, "matched_pairs": pairs_count}, (time4 + time5)

	@staticmethod
	def operation6(driver, database):
		"""
		For each day of the week, calculate total transactions and proportion of outliers.
		"""
		query = """
		WITH ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'] AS day_names
		MATCH (tx:Transaction)
		WITH day_names[tx.date.dayOfWeek - 1] AS day_of_week,
			tx.date.dayOfWeek AS day_num,
			tx
		WITH day_of_week, day_num,
			count(tx) AS total_transactions,
			count(CASE WHEN tx.is_outlier = true THEN 1 END) AS outlier_count
		RETURN day_of_week AS Day,
			total_transactions AS `Total Transactions`,
			outlier_count AS `Outlier Count`,
			round(1.0 * outlier_count / total_transactions, 4) AS `Outlier Proportion`,
			round(100.0 * outlier_count / total_transactions, 2) AS `Outlier (%)`
		ORDER BY day_num ASC
		"""

		with driver.session(database=database) as session:
			result = session.run(query)
			records = [record.data() for record in result]
			summary = result.consume()

		return records, summary.result_available_after / 1000

	@staticmethod
	def save_output(result, filename):
		"""Salva i risultati dell'operazione su disco in formato JSON."""
		filepath = os.path.join(OUTPUT_DIR, f"{filename}.json")
		print(f"Saving operation result to '{filepath}'...")
		start_time = time.time()

		if not os.path.exists(OUTPUT_DIR):
			os.makedirs(OUTPUT_DIR, exist_ok=True)

		with open(filepath, "w", encoding="utf-8") as f:
			json.dump(result, f, indent=4, default=str)

		print("Done in {0:.2f}s\n".format(time.time() - start_time))