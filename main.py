import logging
from concurrent.futures import ThreadPoolExecutor


from config import event_config, lineup_config
from src.ingestion.extract import extract_json
from src.transformation.process_data import process_data

# initialise logging for the pipeline. used across all files
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("logs/pipeline.log"),
        logging.StreamHandler()
    ]
)


if __name__=="__main__":

    """
    Execution starts here. The main function uses multithreading to extract both JSON files
    simultaneously, followed by data processing, and analysis
    """
    

    def run_extract(config):
        """Wrapper function to extract raw JSON data from file paths defined in config."""
        return extract_json(config)

    def run_transformation(func, data, config):
        """Wrapper to clean and normalize and transform raw extracted data."""
        return func(data, config)
    

    ### Data extraction
    # Using ThreadPoolExecutor to run both extracts in parallel
    # Reasoning: Allows concurrent I/O operations, reducing latency if multiple large JSON files or APIs are involved
    with ThreadPoolExecutor() as executor:
        future_lineups = executor.submit(run_extract, lineup_config)
        future_events = executor.submit(run_extract, event_config)

        # Wait and get results
        lineups_data = future_lineups.result()
        events_data = future_events.result()
    

    ### Data transformation
    df_lineup, df_positions, df_events, df_formations, df_events_data = process_data(lineups_data, events_data, lineup_config, event_config)

    

