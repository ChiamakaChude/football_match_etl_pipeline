from src.validation.lineups_validation import run_validations_for_lineups
from src.validation.events_validation import run_validations_for_events
from src.validation.cross_file_consistency_validation import run_cross_file_consistency_validation
from config import validation_config
import logging
import pandas as pd


def run_all_validations(lineups_data, events_data):
    """
    This function orchetrates validation for line up data, events data and cross file consistency validation

    Args:
        lineups_data(pd.DataFrame): Lineups data
        events_data(pd.DataFrame): Events data
    
    Returns:
        tuple:
            data(list[dict]): list of dictionaries of lineups validation results
            data(list[dict]): list of dictionaries of events validation results
            data(list[dict]): list of dictionaries of cross file consistency validation results
    """

    logging.info("Starting data validation")

    # Call validation funtions from other valiation files
    lineups_validation_results = run_validations_for_lineups(lineups_data)
    events_validation_results  = run_validations_for_events(events_data)

    cross_file_consistency_validation_results = run_cross_file_consistency_validation(lineups_data, events_data)

    logging.info("Data validation complete")

    return lineups_validation_results, events_validation_results, cross_file_consistency_validation_results

    