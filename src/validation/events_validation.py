import logging
import pandas as pd
from config import validation_config, event_config, LOGS_DIR

def run_validations_for_events(events_data):
    """
    This function loops through the validation configuration and gets validation funtions specific to event validation checks

    Args:
        events_data(pd.DataFrame): Events data
    
    Returns:
        tuple:
            data(list[dict]): list of dictionaries of validation results
    """

    events_validation_issues = []

    # Get validation rules for events data and parallel(can work on both datasets)
    event_validation_rules = [rule for rule in validation_config if rule['scope'] in ['parallel', 'events']]

    for rule in event_validation_rules:

        logging.info(f"Running validation for {rule['name']}")

        is_valid, invalid_records = rule['validation_function'](events_data, event_config)

        result = {
            'rule_name': rule['name'],
            'severity': rule['severity'],
            'cleaning_action': rule['cleaning_function'],
            'is_valid': is_valid,
            'failed_records': invalid_records,
            'failure_count': len(invalid_records),
            'details': rule['details']
        }

        events_validation_issues.append(result)

    df = pd.DataFrame(events_validation_issues)
    
    # Save to CSV
    df.to_csv(f"{LOGS_DIR}/events_validation.csv", index=False)

    #print( events_validation_issues)
    return events_validation_issues
