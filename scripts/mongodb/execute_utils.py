import os
import time

from bson import json_util

OUTPUT_DIR = os.path.join(os.path.join("..", ".."), "output")

class ExecuteUtils:

	# Execute operation 1
	def operation1(db):
		"""For each customer M,
		identify all customers N who have made transactions at at least four of the same terminals as M,
		and whose total transaction count differs by no more than two compared to M.
		Return the names of M and N, the number of shared terminals, and their respective transaction counts.

		Args:
			db (_type_): the mongodb instance
		"""

		pipeline = [
			{
				"$match": {
					"shared_terminals_count": {
						"$gt": 3
					},
					"$expr": {
						"$lt": [
							{
								"$abs": {
									"$subtract": [
										"$source.transactions_count",
										"$target.transactions_count"
									]
								}
							},
							3
						]
					}
				}
			},
			{
				"$unionWith": {
					"coll": "neighbors",
					"pipeline": [
						{
							"$match": {
								"shared_terminals_count": {
									"$gt": 3
								},
								"$expr": {
									"$lt": [
										{
											"$abs": {
												"$subtract": [
													"$source.transactions_count",
													"$target.transactions_count"
												]
											}
										},
										3
									]
								}
							}
						},
						{
							"$project": {
								"source": "$target",
								"target": "$source",
								"shared_terminals_count": "$shared_terminals_count"
							}
						}
					]
				}
			},
			{
				"$group": {
					"_id": "$source.id",
					"transactions_count": {
						"$first": "$source.transactions_count"
					},
					"n_customers": {
						"$addToSet": {
							"id": "$target.id",
							"transactions_count": "$target.transactions_count",
							"shared_terminals_count": "$shared_terminals_count"
						}
					}
				}
			},
			{
				"$project": {
					"_id": 0,
					"m_customer": "$_id",
					"transactions_count": "$transactions_count",
					"n_customers": "$n_customers"
				}
			},
			{
				"$sort": {
					"m_customer": 1
				}
			}
		]

		start_time = time.time()
		result = db.neighbors.aggregate(pipeline)
		end_time = time.time() - start_time
		return result, end_time

	# Execute operation 2
	def operation2(db):
		"""For every terminal,
		list transactions from the current quarter
		that are more than 30% higher than the median transaction value
		for that terminal in the previous quarter.
		Mark these as “potential outliers”.

		Args:
			db (_type_): the mongodb instance
		"""

		pipeline = [
			{
				"$match": {
					"previous_quarter": {
						"$exists": 1
					}
				}
			},
			{
				"$unwind": "$transactions"
			},
			{
				"$match": {
					"$expr": {
						"$gt": [
							"$transactions.amount",
							{
								"$multiply": [
									"$previous_quarter.median",
									1.3
								]
							}
						]
					}
				}
			},
			{
				"$replaceRoot": {
					"newRoot": "$transactions"
				}
			},
			{
				"$set": {
					"potential_outlier": True
				}
			},
			{
				"$project": {
					"_id": "$id",
					"potential_outlier": "$potential_outlier"
				}
			},
			{
				"$merge": {
					"into": "transactions",
					"on": "_id",
					"whenMatched": "merge",
					"whenNotMatched": "discard"
				}
			}
		]

		start_time = time.time()
		result = db.terminal_quarter_stats.aggregate(pipeline)
		end_time = time.time() - start_time
		return result, end_time

	# Execute operation 3
	def operation3(db, customer):
		"""Given a user u,
		determine the “co-customer network CNk of degree k”.
		A customer y belongs CNk(u) if there is a path
		“u1-t1-u2-t2-…tk-1-uk“ such that u1=u, uk=y, and
		for each 1<=I,j<=k, ui <> uj, and
		t1,..tk-1 are the terminals on which a transaction occurred.
		Please, note that depending on the adopted model,
		the computation of CNk(u) could be quite complicated.
		Consider therefore at least the computation of CC3(u) (i.e. the co-customer network of degree 3).

		Args:
			db (_type_): the mongodb instance
			customer (int): the customer for whom the third-degree co-customer network is to be determined
		"""

		pipeline = [
			{
				"$match": {
					"source.id": customer
				}
			},
			{
				"$project": {
					"_id": 0,
					"u1": "$source.id",
					"u2": "$target.id"
				}
			},
			{
				"$lookup": {
					"from": "neighbors",
					"let": {
						"u2": "$u2"
					},
					"pipeline": [
						{
							"$match": {
								"$expr": {
									"$or": [
										{
											"$eq": [
												"$source.id",
												"$$u2"
											]
										},
										{
											"$eq": [
												"$target.id",
												"$$u2"
											]
										}
									]
								}
							}
						},
						{
							"$project": {
								"_id": 0,
								"u3": {
									"$cond": [
										{
											"$eq": [
												"$source.id",
												"$$u2"
											]
										},
										"$target.id",
										"$source.id"
									]
								}
							}
						}
					],
					"as": "ccn2"
				}
			},
			{
				"$unwind": "$ccn2"
			},
			{
				"$project": {
					"u1": 1,
					"u2": 1,
					"u3": "$ccn2.u3"
				}
			},
			{
				"$match": {
					"$expr": {
						"$and": [
							{
								"$ne": [
									"$u1",
									"$u2"
								]
							},
							{
								"$ne": [
									"$u2",
									"$u3"
								]
							},
							{
								"$ne": [
									"$u1",
									"$u3"
								]
							}
						]
					}
				}
			},
			{
				"$group": {
					"_id": "$u1",
					"ccn3": {
						"$addToSet": "$u3"
					}
				}
			},
			{
				"$project": {
					"_id": 0,
					"user": "$_id",
					"ccn3_count": {
						"$size": "$ccn3"
					},
					"ccn3": {
						"$sortArray": {
							"input": "$ccn3",
							"sortBy": 1
						}
					}
				}
			}
		]

		start_time = time.time()
		result = db.neighbors.aggregate(pipeline)
		end_time = time.time() - start_time
		return result, end_time

	# Execute operation 4
	def operation4(db):
		"""Extend transactions with required fields.

		Args:
			db (_type_): the mongodb instance
		"""

		pipeline = [
			{
				"$set": {
					"payment_method": {
						"$arrayElemAt": [
							["credit card", "mobile payment", "paypal"],
							{
								"$floor": {
									"$multiply": [{"$rand": {}}, 3]
								}
							}
						]
					},
					"promotional_offer": {
						"$arrayElemAt": [
							[True, False],
							{
								"$floor": {
									"$multiply": [{"$rand": {}}, 2]
								}
							}
						]
					},
					"rating": {
						"$add": [
							1,
							{
								"$floor": {
									"$multiply": [{"$rand": {}}, 4]
								}
							}
						]
					}
				}
			}
		]

		start_time = time.time()
		db.transactions.update_many({}, pipeline)
		end_time = time.time() - start_time
		return None, end_time

	# Save results to disk
	def save_output(result, filename):
		"""Save the result to the output directory in json format

		Args:
			result (cursor): the output result of an aggregation operation
			filename (string): the filename (without extension)
		"""

		print(f"Saving operation result to '{os.path.join(OUTPUT_DIR, f"{filename}.json")}'...")
		start_time = time.time()
		count = 0
		if not os.path.exists(OUTPUT_DIR):
			os.makedirs(OUTPUT_DIR)
		with open(os.path.join(OUTPUT_DIR, f"{filename}.json"), "w") as f:
			f.write("[\n")
			first = True
			for doc in result:
				if not first:
					f.write(",\n")

				f.write("\t")
				f.write(json_util.dumps(doc))

				first = False
				# count += 1
				# if count % 100 == 0:
				#	print(f"Written {count} documents in {time.time() - start_time:.2f}s")
			f.write("\n]")
		print("Done in {0:.2}s\n".format(time.time() - start_time))
