import os
from dotenv import load_dotenv
load_dotenv()
from neo4j import GraphDatabase

class Neo4jConnection:
    def __init__(self):
        self.uri = os.getenv("NEO4J_URI")
        self.username = os.getenv("NEO4J_USERNAME")
        self.password = os.getenv("NEO4J_PASSWORD")
        self.database = os.getenv("NEO4J_DATABASE")
        self.driver=GraphDatabase.driver(self.uri,auth=(self.username,self.password))

    def verify_connection(self):
        self.driver.verify_connectivity()
        print("Successfully connected to Neo4j")

    def close(self):
        self.driver.close()
