import logging
import pandas as pd
#from src.transformation.clean import clean_schema, convert_to_df, clean_types, save_staged_data


def clean_events(data: list, data_config: dict, validation_results):

    """
    This function loops through the validation result and gets cleaning funtions specific to failed validation checks

    Args:
        data(pd.DataFrame): events data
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
                # All other cleaning functions work on DataFrame
                cleaned_data = result["cleaning_action"](cleaned_data, data_config, result["failed_records"])

    return cleaned_data

