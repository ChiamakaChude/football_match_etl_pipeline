import logging
import pandas as pd
from config import validation_config, event_config, LOGS_DIR

def run_cross_file_consistency_validation(lineups_data, events_data) -> list[dict]:
    """
    This function loops through the validation configuration and gets validation funtions specific to cross file consistency checks

    Args:
        lineups_data(pd.DataFrame): Lineups data
        events_data(pd.DataFrame): Events data
    
    Returns:
        tuple:
            data(list[dict]): list of dictionaries of validation results
    """

    cross_file_consistency_validation_issues = []

    # Get validation rules for cross file consistency checks
    cross_file_consistency_validation_rules = [rule for rule in validation_config if rule['scope'] == 'cross_file_consistency']
    
    for rule in cross_file_consistency_validation_rules:

        logging.info(f"Running validation for {rule['name']}")

        is_valid, invalid_records = rule['validation_function'](lineups_data, events_data)

        result = {
            'rule_name': rule['name'],
            'severity': rule['severity'],
            'cleaning_action': rule['cleaning_function'],
            'is_valid': is_valid,
            'failed_records': invalid_records,
            'failure_count': len(invalid_records),
            'details': rule['details']
        }

        cross_file_consistency_validation_issues.append(result)

    df = pd.DataFrame(cross_file_consistency_validation_issues)
    
    # Save to CSV
    df.to_csv(f"{LOGS_DIR}/cross_file_validation.csv", index=False)

    #print(cross_file_consistency_validation_issues)
    return cross_file_consistency_validation_issues

