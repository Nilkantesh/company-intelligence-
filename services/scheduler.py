"""Background scheduling entry point.

Run separately from the web process once a permitted provider is configured.
Example future jobs: exchange filings every 15-30 min; news every 30-60 min.
"""
def start_scheduler():
    raise NotImplementedError("Add provider credentials and ingestion jobs before scheduling.")
