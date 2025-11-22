import logging
import pandas as pd


def clean_lineups(data: list, data_config: dict, validation_results:list[dict]) -> pd.DataFrame:
    """
    This function loops through the validation result and gets cleaning funtions specific to failed validation checks

    Args:
        data(pd.DataFrame): Lineups data
        data_config(dict): file configurations
        validation_results: validation results gotten from data validation
    
    Returns:
        tuple:
            data(list[dict]): cleaned data
    """

    cleaned_data = pd.DataFrame(data)  # start as DataFrame for subsequent cleanings

    for result in validation_results:
        if not result["is_valid"] and result["cleaning_action"] != "":
            # Schema validation works on list of dicts
            if result["rule_name"] == "validate_schema":
                cleaned_data = pd.DataFrame(
                    result["cleaning_action"](data, data_config, result["failed_records"])
                )
            else:
                cleaned_data = result["cleaning_action"](cleaned_data, data_config, result["failed_records"])

    return cleaned_data
