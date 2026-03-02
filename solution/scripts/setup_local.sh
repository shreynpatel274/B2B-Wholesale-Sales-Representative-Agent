#!/bin/bash
# scripts/setup_local.sh
# Sets up the local development environment for the B2B Sales Agent

set -e

echo "Setting up B2B Sales Representative Agent local environment..."

# 1. Create Virtual Environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "Virtual environment created."
fi

# Step 2: Activate virtual environment
source venv/bin/activate
echo "Virtual environment activated."

# Step 3: Install dependencies
echo "Installing pip requirements (databricks-cli, databricks-sdk, databricks-sql-connector, databricks-langchain, mlflow, pandas, pydantic, langchain, langchain-community, langgraph)..."
pip install --upgrade pip
pip install databricks-cli databricks-sdk databricks-sql-connector databricks-langchain mlflow pandas pydantic langchain langchain-community langgraph

echo "Setup complete! Run 'source venv/bin/activate' to start."
