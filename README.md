# Luka Trading Platform

Luka is a personal data engineering project I built to automate stock market analysis, generate AI-assisted investment reports, and monitor the performance of trading bots.

The platform covers the entire data lifecycle, from collecting raw financial data and transforming it into structured datasets to delivering actionable insights through an investment dashboard.

## Key Features

- **Automated Data Pipelines** – Collect and process daily stock market data using Apache Airflow.
- **Data Warehousing & Modelling** – Transform raw financial data into analytical datasets using dbt and Snowflake.
- **AI-Powered Market Analysis** – Generate market reports and stock recommendations using LangGraph and LLMs.
- **Trading Performance Analytics** – Track trading history, returns, and win rates across individual trading bots.
- **Investment Dashboard** – Monitor investment accounts, portfolio holdings, and trading performance through a Spring Boot web application.

## Architecture

![Batch data flow connecting Airflow, FastAPI, Redis, Celery, LangGraph, Snowflake, dbt, and the web application](web-application/spring/luka_stock_web-main/docs/batch-execution-data-flow.png)

1. Airflow schedules batch runs, and FastAPI publishes jobs to a Redis-backed queue.
2. Celery workers run the LangGraph analysis workflows. Snowflake stores the analysis results and market data.
3. dbt cleans daily price data and calculates returns, moving averages, and volatility for each ticker.
4. The Spring MVC application queries Snowflake and displays portfolio holdings, bot trades, and market data.

The diagram shows the full system design. An end-to-end batch run requires Snowflake source data and connection settings for each module. The web application README explains which components the public code supports and how to configure them.

## Components

| Module | Role | Documentation |
| --- | --- | --- |
| FastAPI · Celery | Accept batch requests and queue jobs | [API service](API%20Services/fastapi/README.md) |
| LangGraph | Generate buy signals and run market analysis workflows | [AI agent](ai-agent/langgraph/README.md) |
| Airflow | Schedule batch jobs and orchestrate dbt runs | [Airflow](orchestration-etl/airflow/README.md) |
| dbt · Snowflake | Clean daily price data and model returns and volatility | [dbt project](orchestration-etl/dbt/dbt-portfolio/portfolio/README.md) |
| Spring MVC · JSP | Display portfolios, bot performance, investment scenarios, and market information | [Web application](web-application/spring/luka_stock_web-main/README.md) |

## Public Release Scope

This portfolio repository contains selected components of Luka Trading Platform, including batch workflows, dbt models, and web application code. Additional components, deployment configuration, and operational data are kept private.

Some modules also support a live service. For security reasons, the public release includes only portions of their source code.

## Roadmap (TO-BE)

These capabilities are planned additions to Luka Trading Platform.

- **Apache Kafka** — Add event streaming to the data pipeline.
- **Apache Spark** — Add distributed processing for larger datasets.
- **Quantitative analysis** — Expand the dbt models to cover a wider range of market and trading metrics.
