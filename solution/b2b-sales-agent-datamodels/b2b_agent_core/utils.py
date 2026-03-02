import os
import logging
import pandas as pd
from typing import Optional, Dict, Any, List

logger = logging.getLogger("b2b_agent_core.utils")

class DatabricksUCUtils:
    """
    Utility class for executing queries against Unity Catalog.
    Handles dynamic connection resolution whether running locally,
    in a Databricks Notebook, or from Model Serving endpoints.
    """
    
    def __init__(self, catalog: str = "b2b_wholesale_agent_dev", schema: str = "retail"):
        self.catalog = catalog
        self.schema = schema
        # Default to Serverless Starter Warehouse if not specifically overridden
        self.warehouse_id = os.environ.get("DATABRICKS_SQL_WAREHOUSE_ID", "e08b77699967402e")
        self._spark = None
        
        # Determine execution environment
        self.is_databricks_env = "DATABRICKS_RUNTIME_VERSION" in os.environ
        
        if self.is_databricks_env:
            try:
                from pyspark.sql import SparkSession
                self._spark = SparkSession.builder.getOrCreate()
            except ImportError:
                logger.warning("Running in Databricks but PySpark not found. Falling back to SQL Warehouse API.")
        
    def execute_query(self, query: str) -> pd.DataFrame:
        """
        Executes a SQL query against Unity Catalog.
        Prioritizes native Spark SQL if available for speed, falls back to Databricks SQL Connector.
        """
        # Inject catalog/schema into query formatting
        formatted_query = query.format(
            catalog=self.catalog,
            schema=self.schema
        )
        
        logger.debug(f"Executing Query:\n{formatted_query}")
        
        if self._spark and "LIMIT" in formatted_query.upper():
            # Fast-path native PySpark for simple fetching
            return self._spark.sql(formatted_query).toPandas()
        else:
            # Full DB SQL connector path (Ideal for Model Serving)
            return self._execute_via_sql_connector(formatted_query)
            
    def _execute_via_sql_connector(self, query: str) -> pd.DataFrame:
        """Connects via DB SQL API (Requires DATABRICKS_HOST and DATABRICKS_TOKEN)"""
        try:
            from databricks import sql
            import databricks.sdk as sdk
            
            # Use SDK to resolve credentials automatically based on profile
            # If DATABRICKS_CONFIG_PROFILE is set, it uses that. Otherwise 'DEFAULT' or the only available profile.
            if not os.environ.get("DATABRICKS_CONFIG_PROFILE"):
                import configparser
                cfg_path = os.path.expanduser("~/.databrickscfg")
                if os.path.exists(cfg_path):
                    parser = configparser.ConfigParser()
                    parser.read(cfg_path)
                    sections = parser.sections()
                    if sections and "DEFAULT" not in sections:
                        os.environ["DATABRICKS_CONFIG_PROFILE"] = sections[0]
                        
            config = sdk.core.Config()
            
            host = config.host
            token = config.token
            
            if not host or not self.warehouse_id:
                raise ValueError(
                    "Databricks configuration unresolved. Please set DATABRICKS_CONFIG_PROFILE to a valid ~/.databrickscfg profile, "
                    "or ensure DATABRICKS_HOST and DATABRICKS_SQL_WAREHOUSE_ID are provided."
                )
                
            with sql.connect(
                server_hostname=host.replace("https://", ""),
                http_path=f"/sql/1.0/warehouses/{self.warehouse_id}",
                access_token=token
            ) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(query)
                    result = cursor.fetchall()
                    # Convert to DataFrame
                    if not result:
                        return pd.DataFrame()
                    columns = [desc[0] for desc in cursor.description]
                    return pd.DataFrame(result, columns=columns)
                    
        except ImportError:
            raise ImportError("Please install databricks-sql-connector: `pip install databricks-sql-connector`")
        except Exception as e:
            logger.error(f"SQL Execution Failed: {str(e)}")
            raise
            
    def write_audit_log(self, session_id: str, rationale: str, tool_called: str, policy_violation: bool):
        """Dedicated utility for writing to the Control Plane tables."""
        import uuid
        import datetime
        
        execution_id = str(uuid.uuid4())
        ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Sanitize for SQL insertion and escape curly braces to protect against python string formatter errors
        safe_rationale = rationale.replace("'", "''").replace("{", "{{").replace("}", "}}")
        
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.control_agent_decisions_audit 
        (decision_id, session_id, timestamp, rationale, tool_called, policy_violation_flag)
        VALUES ('{execution_id}', '{session_id}', '{ts}', '{safe_rationale}', '{tool_called}', {policy_violation})
        """
        
        # Execute fire-and-forget
        try:
            self.execute_query(query)
        except Exception as e:
            logger.error(f"Failed to write audit log: {e}")

    def write_interaction_log(self, account_id: str, channel: str, message_direction: str, payload_text: str, detected_intent: str, ab_test_variant: str = 'Standard_V1'):
        """Dedicated utility for logging conversational interactions."""
        import uuid
        import datetime
        
        interaction_id = str(uuid.uuid4())
        ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        safe_message = payload_text.replace("'", "''").replace("{", "{{").replace("}", "}}")
        
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.control_interaction_log 
        (interaction_id, account_id, timestamp, channel, message_direction, payload_text, detected_intent, ab_test_variant)
        VALUES ('{interaction_id}', '{account_id}', '{ts}', '{channel}', '{message_direction}', '{safe_message}', '{detected_intent}', '{ab_test_variant}')
        """
        
        try:
            self.execute_query(query)
        except Exception as e:
            logger.error(f"Failed to write interaction log: {e}")

    def write_tool_execution_log(self, tool_name: str, request_payload: str, response_code: int, latency_ms: int):
        """Dedicated utility for logging agent tool executions."""
        import uuid
        
        execution_id = str(uuid.uuid4())
        safe_payload = str(request_payload).replace("'", "''").replace("{", "{{").replace("}", "}}")
        
        query = f"""
        INSERT INTO {self.catalog}.{self.schema}.control_tool_execution_log 
        (execution_id, tool_name, request_payload, response_code, latency_ms)
        VALUES ('{execution_id}', '{tool_name}', '{safe_payload}', {response_code}, {latency_ms})
        """
        
        try:
            self.execute_query(query)
        except Exception as e:
            logger.error(f"Failed to write tool execution log: {e}")
