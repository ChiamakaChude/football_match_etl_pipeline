import logging
import pandas as pd
from config import validation_config, lineup_config, LOGS_DIR

def run_validations_for_lineups(lineups_data):
    """
    This function loops through the validation configuration and gets validation funtions specific to lineup data validation checks

    Args:
        lineups_data(pd.DataFrame): Lineups data
    
    Returns:
        tuple:
            data(list[dict]): list of dictionaries of validation results
    """

    lineups_validation_issues = []

    # Get validation rules for lineups data and parallel(can work on both datasets)
    rules = [rule for rule in validation_config if rule['scope'] in ['parallel', 'lineups']]

    for rule in rules:

        logging.info(f"Running validation for {rule['name']}")

        is_valid, invalid_records = rule['validation_function'](lineups_data, lineup_config)

        result = {
            'rule_name': rule['name'],
            'severity': rule['severity'],
            'cleaning_action': rule['cleaning_function'],
            'is_valid': is_valid,
            'failed_records': invalid_records,
            'failure_count': len(invalid_records),
            'details': ''#validation_output['details']
        }

        lineups_validation_issues.append(result)

    df = pd.DataFrame(lineups_validation_issues)
    
    # Save to CSV
    df.to_csv(f"{LOGS_DIR}/lineups_validation.csv", index=False)

    #print( lineups_validation_issues)
    return lineups_validation_issues
