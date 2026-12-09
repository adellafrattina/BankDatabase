import time

import pandas as pd

import pymongo

# Utility class
class LoadUtils:

	# Load customers
	def load_customers(db, customers_path):
		start_time = time.time()
		print(f"Reading '{customers_path}'...")
		customers = pd.read_csv(customers_path)
		print(f"Creating customers collection...")
		timer_start = time.time()
		db.customers.insert_many(customers.to_dict("records"))
		timer_end = time.time() - timer_start
		print(f"Number of documents: {db.customers.count_documents({})}")
		print("Done in {0:.2}s\n".format(time.time() - start_time))
		return timer_end

	# Load terminals
	def load_terminals(db, terminals_path):
		start_time = time.time()
		print(f"Reading '{terminals_path}'...")
		terminals = pd.read_csv(terminals_path)
		print(f"Creating terminals collection...")
		timer_start = time.time()
		db.terminals.insert_many(terminals.to_dict("records"))
		timer_end = time.time() - timer_start
		print(f"Number of documents: {db.terminals.count_documents({})}")
		print("Done in {0:.2}s\n".format(time.time() - start_time))
		return timer_end

	# Load transactions
	def load_transactions(db, transactions_path):
		start_time = time.time()
		print(f"Reading '{transactions_path}'...")
		transactions = pd.read_csv(transactions_path)
		print(f"Converting datatypes...")
		transactions["date"] = pd.to_datetime(transactions["date"])
		print("Preparing documents...")
		records = transactions.to_dict("records")
		for doc in records:
			if doc["fraud"] == 1:
				doc["fraud"] = True
			else:
				doc.pop("fraud")
		print(f"Creating transactions collection...")
		timer_start = time.time()
		db.transactions.insert_many(records)
		timer_end = time.time() - timer_start
		print(f"Number of documents: {db.transactions.count_documents({})}")
		print("Done in {0:.2}s\n".format(time.time() - start_time))
		return timer_end

	# Create neighbors collection
	def create_neighbors(db):
		pipeline = [
			{
				"$group": {
					"_id": "$customer_id",
					"tx_count": {
						"$sum": 1
					},
					"terminals": {
						"$addToSet": "$terminal_id"
					}
				}
			},
			{
				"$unwind": "$terminals"
			},
			{
				"$group": {
					"_id": "$terminals",
					"customers": {
						"$push": {
							"customer": "$_id",
							"tx_count": "$tx_count"
						}
					},
					"customers_count": {
						"$sum": 1
					}
				}
			},
			{
				"$project": {
					"_id": "$_id",
					"customers": {
						"$sortArray": {
							"input": "$customers",
							"sortBy": {
								"customer": 1
							}
						}
					},
					"customers_count": "$customers_count"
				}
			},
			{
				"$project": {
					"pairs": {
						"$reduce": {
							"input": {
								"$map": {
									"input": {
										"$range": [
											0,
											"$customers_count"
										]
									},
									"as": "i",
									"in": {
										"$map": {
											"input": {
												"$range": [
													{
														"$add": [
															"$$i",
															1
														]
													},
													"$customers_count"
												]
											},
											"as": "j",
											"in": {
												"source": {
													"$arrayElemAt": [
														"$customers.customer",
														"$$i"
													]
												},
												"source_tx_count": {
													"$arrayElemAt": [
														"$customers.tx_count",
														"$$i"
													]
												},
												"target": {
													"$arrayElemAt": [
														"$customers.customer",
														"$$j"
													]
												},
												"target_tx_count": {
													"$arrayElemAt": [
														"$customers.tx_count",
														"$$j"
													]
												},
												"terminal": "$_id"
											}
										}
									}
								}
							},
							"initialValue": [],
							"in": {
								"$concatArrays": [
									"$$value",
									"$$this"
								]
							}
						}
					}
				}
			},
			{
				"$unwind": "$pairs"
			},
			{
				"$group": {
					"_id": {
						"source": "$pairs.source",
						"target": "$pairs.target"
					},
					"source_tx_count": {
						"$first": "$pairs.source_tx_count"
					},
					"target_tx_count": {
						"$first": "$pairs.target_tx_count"
					},
					"shared_terminals": {
						"$addToSet": "$pairs.terminal"
					}
				}
			},
			{
				"$project": {
					"_id": 0,
					"source": {
						"id": "$_id.source",
						"transactions_count": "$source_tx_count"
					},
					"target": {
						"id": "$_id.target",
						"transactions_count": "$target_tx_count"
					},
					"shared_terminals_count": {
						"$size": "$shared_terminals"
					}
				}
			},
			{
				"$merge": {
					"into": "neighbors",
					"whenMatched": "replace",
					"whenNotMatched": "insert"
				}
			}
		]

		start_time = time.time()
		print("Creating neighbors collection...")
		db.transactions.aggregate(pipeline)
		print("Creating indexes...")
		db.neighbors.create_index("source.id")
		db.neighbors.create_index("target.id")
		end_time = time.time() - start_time
		print(f"Number of documents: {db.neighbors.count_documents({})}")
		print("Done in {0:.2}s\n".format(end_time))
		return end_time

	# Create terminal quarter stats collection
	def create_terminal_quarter_stats(db):
		create_pipeline = [
			{
				"$set": {
					"year": {
						"$year": "$date"
					},
					"quarter": {
						"$ceil": {
							"$divide": [
								{
									"$month": "$date"
								},
								3
							]
						}
					}
				}
			},
			{
				"$group": {
					"_id": {
						"terminal_id": "$terminal_id",
						"year": "$year",
						"quarter": "$quarter"
					},
					"median": {
						"$percentile": {
							"input": "$amount",
							"p": [0.5],
							"method": "approximate"
						}
					},
					"transactions": {
						"$push": {
							"id": "$_id",
							"amount": "$amount"
						}
					}
				}
			},
			{
				"$project": {
					"_id": 0,
					"terminal_id": "$_id.terminal_id",
					"year": "$_id.year",
					"quarter": "$_id.quarter",
					"median": {
						"$arrayElemAt": ["$median", 0]
					},
					"transactions": "$transactions",
					"previous_quarter": {
						"year": {
							"$cond": [
								{
									"$gt": [
										"$_id.quarter",
										1
									]
								},
								"$_id.year",
								{
									"$subtract": [
										"$_id.year",
										1
									]
								}
							]
						},
						"quarter": {
							"$cond": {
								"if": {
									"$gt": [
										"$_id.quarter",
										1
									]
								},
								"then": {
									"$subtract": [
										"$_id.quarter",
										1
									]
								},
								"else": 4
							}
						}
					}
				}
			},
			{
				"$merge": {
					"into": "terminal_quarter_stats",
					"whenMatched": "replace",
					"whenNotMatched": "insert"
				}
			}
		]

		link_pipeline = [
			{
				"$lookup": {
					"from": "terminal_quarter_stats",
					"let": {
						"terminal_id": "$terminal_id",
						"p_year": "$previous_quarter.year",
						"p_quarter": "$previous_quarter.quarter"
					},
					"pipeline": [
						{
							"$match": {
								"$expr": {
									"$and": [
										{
											"$eq": [
												"$terminal_id",
												"$$terminal_id"
											]
										},
										{
											"$eq": [
												"$year",
												"$$p_year"
											]
										},
										{
											"$eq": [
												"$quarter",
												"$$p_quarter"
											]
										}
									]
								}
							}
						},
						{
							"$project": {
								"_id": 0,
								"year": 1,
								"quarter": 1,
								"median": 1
							}
						}
					],
					"as": "previous_quarter"
				}
			},
			{
				"$unwind":
				{
					"path": "$previous_quarter",
					"preserveNullAndEmptyArrays": True
				}
			},
			{
				"$merge": {
					"into": "terminal_quarter_stats",
					"on": ["terminal_id", "year", "quarter"],
					"whenMatched": "replace",
					"whenNotMatched": "fail"
				}
			}
		]

		start_time = time.time()
		print("Creating terminal_quarter_stats collection...")
		db.transactions.aggregate(create_pipeline)
		print("Creating indexes...")
		db.terminal_quarter_stats.create_index(
			[
				("terminal_id", pymongo.ASCENDING),
				("year", pymongo.ASCENDING),
				("quarter", pymongo.ASCENDING)
			],
			unique=True
		)
		print("Linking quarters to their previous...")
		db.terminal_quarter_stats.aggregate(link_pipeline)
		end_time = time.time() - start_time
		print(f"Number of documents: {db.terminal_quarter_stats.count_documents({})}")
		print("Done in {0:.2}s\n".format(end_time))
		return end_time
