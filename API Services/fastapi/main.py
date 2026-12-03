import logging  # 1. Import the logging module
from uuid import uuid4
from fastapi import FastAPI
from pydantic import BaseModel
from celery_app import celery_app

# 2. Create a logger configured to write to the Uvicorn console
logger = logging.getLogger("uvicorn.error")

app = FastAPI()


class TradingRequest(BaseModel):
    symbols: list[str]


class MacroRequest(BaseModel):
    as_of: str | None = None


jobs = {}


@app.get("/")  # GET /
def root():
    return {"message": "Hello World"}


@app.get("/items/{item_id}")  # GET / items/{item_id}
def read_item(item_id):
    return {"item_id": item_id}


@app.post("/run-batch")
async def run_batch(request: TradingRequest):
    # The logger is ready to use.
    logger.info(f" [FastAPI] 받은 데이터 : {request.symbols}")

    job_id = str(uuid4())

    jobs[job_id] = {
        "status": "QUEUED",
        "symbols": request.symbols,
    }

    # Connect a job queue such as Celery or RQ later.
    task = celery_app.send_task(
        "trading.execute",
        args=[request.symbols]
    )

    return {
        "job_id": job_id,
        "status": "QUEUED"
    }

@app.post("/report-batch")
async def report_batch():

    job_id = str(uuid4())

    jobs[job_id] = {
        "status": "QUEUED"
    }

    # Connect a job queue such as Celery or RQ later.
    task = celery_app.send_task(
        "report.execute2"
    )
    return {
        "job_id": job_id,
        "status": "QUEUED"
    }

@app.post("/senario-batch-kor")
async def senario_batch_kor():

    job_id = str(uuid4())

    jobs[job_id] = {
        "status": "QUEUED"
    }

    # Connect a job queue such as Celery or RQ later.
    task = celery_app.send_task(
        "trading.buy1.senario.execute"
    )
    return {
        "job_id": job_id,
        "status": "QUEUED"
    }

@app.post("/senario-batch-us")
async def senario_batch_us():

    job_id = str(uuid4())

    jobs[job_id] = {
        "status": "QUEUED"
    }

    # Connect a job queue such as Celery or RQ later.
    task = celery_app.send_task(
        "trading.buy2.senario.execute"
    )
    return {
        "job_id": job_id,
        "status": "QUEUED"
    }


@app.post("/senario-batch-buy3")
async def senario_batch_buy3():

    job_id = str(uuid4())

    jobs[job_id] = {
        "status": "QUEUED"
    }

    task = celery_app.send_task(
        "trading.buy3.senario.execute"
    )
    return {
        "job_id": job_id,
        "status": "QUEUED"
    }


@app.post("/senario-batch-buy4")
async def senario_batch_buy4():

    job_id = str(uuid4())

    jobs[job_id] = {
        "status": "QUEUED"
    }

    task = celery_app.send_task(
        "trading.buy4.senario.execute"
    )
    return {
        "job_id": job_id,
        "status": "QUEUED"
    }


@app.post("/macro-batch")
async def macro_batch(request: MacroRequest = MacroRequest()):
    logger.info("[FastAPI] macro.execute as_of=%s", request.as_of)

    job_id = str(uuid4())

    jobs[job_id] = {
        "status": "QUEUED",
        "as_of": request.as_of,
    }

    celery_app.send_task(
        "macro.execute",
        kwargs={"as_of": request.as_of},
    )

    return {
        "job_id": job_id,
        "status": "QUEUED",
    }
