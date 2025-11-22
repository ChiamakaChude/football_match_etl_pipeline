import logging
import os
import datetime
import pandas as pd
import json


def clean_schema(data: list, data_config: dict, failed_records: list[dict]) -> list:
    """
    Remove all records from data that failed schema validation.
    Args:
        data(pd.DataFrame): The dataframe to clean
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
        failed_records(list[dict]): list of dictionaries of failed records
    
    Returns:
        tuple:
            data(list): cleaned data
    """
    bad_indices = {rec["record_index"] for rec in failed_records}
    cleaned_data = [row for i, row in enumerate(data) if i not in bad_indices]

    return cleaned_data

def convert_to_df(data: list) -> pd.DataFrame:
    dataframe = pd.DataFrame(data)
    return dataframe


def clean_types(data: pd.DataFrame, data_config: dict, failed_records: list[dict]) -> pd.DataFrame:
    """
    Clean only the columns that failed type validation, using expected types from failed_records.
    Args:
        data(pd.DataFrame): The dataframe to clean
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
        failed_records(list[dict]): list of dictionaries of failed records: {"match_date": datetime.datetime}
    
    Returns:
        tuple:
            data(pd.DataFrame): cleaned data
    """

    file_name = data_config.get("file_name", "unknown_file")
    data = pd.DataFrame(data)

    logging.info(f"[TYPE CLEANING] Start cleaning for {file_name}")
    logging.info(f"[TYPE CLEANING] Columns to be cleaned based on failed_records: {failed_records}")

    rejected_records = []

    for failure in failed_records:
        col, expected = list(failure.items())[0]  

        logging.info(f"[TYPE CLEANING] Processing column '{col}' — expected type: {expected}")

        if col not in data.columns:
            logging.warning(f"[TYPE CLEANING] Skipped — column '{col}' not found in dataframe")
            continue

        try:
            #  DATETIME 
            if expected is datetime.datetime:
                logging.info(f"[TYPE CLEANING] Converting '{col}' to datetime...")
                before_nulls = data[col].isna().sum()

                # handling for epoch and string formats
                s = data[col]
                if pd.api.types.is_numeric_dtype(s):
                    data[col] = pd.to_datetime(s, unit="ms", errors="coerce")
                else:
                    # Check if match_date column exists
                    if 'match_date' in data.columns:
                        # Combine match_date with time string
                        combined = data['match_date'].astype(str) + ' ' + s.astype(str)
                        data[col] = pd.to_datetime(combined, errors="coerce")

                after_nulls = data[col].isna().sum()
                logging.info(f"[TYPE CLEANING] Datetime conversion completed on '{col}'. "
                             f"Nulls before: {before_nulls}, after: {after_nulls}")

            # DICT 
            elif expected is dict:
                logging.info(f"[TYPE CLEANING] Ensuring '{col}' contains dictionaries...")

                def ensure_dict(x):
                    if isinstance(x, dict) or pd.isna(x):
                        return x
                    try:
                        return json.loads(x)
                    except:
                        return None

                before_nulls = data[col].isna().sum()
                data[col] = data[col].apply(ensure_dict)
                after_nulls = data[col].isna().sum()

                logging.info(f"[TYPE CLEANING] Dict enforcement completed on '{col}'. "
                             f"Nulls before: {before_nulls}, after: {after_nulls}")

            # OTHER TYPES 
            else:
                logging.info(f"[TYPE CLEANING] Attempting astype({expected}) for '{col}'...")
                before_nulls = data[col].isna().sum()
                data[col] = data[col].astype(expected, errors="ignore")
                after_nulls = data[col].isna().sum()

                logging.info(f"[TYPE CLEANING] astype cleaning completed on '{col}'. "
                             f"Nulls before: {before_nulls}, after: {after_nulls}")

            # Removing invalid values 
            invalid_mask = data[col].isna()
            num_invalid = invalid_mask.sum()

            if num_invalid > 0:
                invalid_rows = data[invalid_mask]
                rejected_records.append(invalid_rows)
                data = data[~invalid_mask]

                logging.warning(f"[TYPE CLEANING] {num_invalid} invalid rows dropped for '{col}'")

        except Exception as e:
            logging.error(f"[TYPE CLEANING] ERROR while cleaning column '{col}' in {file_name}: {e}")

    if rejected_records:
        total_rejected = sum(len(df) for df in rejected_records)
        logging.info(f"[TYPE CLEANING] Total rejected rows across all columns: {total_rejected}")
    else:
        logging.info(f"[TYPE CLEANING] No rejected rows — all cleaned successfully")

    logging.info(f"[TYPE CLEANING] Completed for {file_name}. Final shape: {data.shape}")
    
    return data


def clean_duplicates(data: pd.DataFrame, data_config: dict, failed_records: list[dict]) -> pd.DataFrame:
    """
    Remove duplicated records — but keep exactly one copy per duplicate group.

    failed_records is first converted to a DataFrame for inspection / logging.
    Args:
        data(pd.DataFrame): The dataframe to clean
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
        failed_records(list[dict]): list of dictionaries of failed records
    
    Returns:
        tuple:
            data(pd.DataFrame): cleaned data
    """

    file_name = data_config.get("file_name", "unknown_file")
    logging.info(f"[DUP CLEANING] Starting duplicate cleaning for {file_name}")

    #  Convert failed_records to dataframe for visibility/logging 
    try:
        failed_df = pd.DataFrame(failed_records)
        logging.info(f"[DUP CLEANING] Failed duplicates DF preview:\n{failed_df.head()}")
    except Exception as e:
        logging.error(f"[DUP CLEANING] Could not convert failed_records to DataFrame: {e}")
        failed_df = None

    data = pd.DataFrame(data)  # ensure its a DataFrame

    # Identify duplicated ID
    id_column = "id" 
    if id_column not in failed_df.columns:
        logging.error(f"[DUP CLEANING] ID column '{id_column}' not found in failed records. Cannot clean duplicates.")
        return data

    # Find duplicated IDs in failed_df
    duplicated_ids = failed_df[id_column].duplicated(keep='first')
    unique_duplicate_ids = failed_df.loc[duplicated_ids, id_column].unique()
    logging.info(f"[DUP CLEANING] Found {len(unique_duplicate_ids)} unique duplicate IDs in failed records.")

    # Remove one row per duplicate from main data
    rows_to_drop = []
    for dup_id in unique_duplicate_ids:
        # Get all rows in data with this ID
        dup_rows = data[data[id_column] == dup_id]
        if len(dup_rows) > 1:
            # Drop the second occurrence. The first one is kept
            row_to_drop = dup_rows.index[1]
            rows_to_drop.append(row_to_drop)
            logging.info(f"[DUP CLEANING] Dropping one duplicate row for ID {dup_id}")
    
    if rows_to_drop:
        data = data.drop(index=rows_to_drop)
        logging.info(f"[DUP CLEANING] Dropped {len(rows_to_drop)} rows from {file_name} based on duplicates.")
    else:
        logging.info("[DUP CLEANING] No rows to drop. All duplicates already handled.")

    logging.info(f"[DUP CLEANING] Duplicate cleaning complete. Cleaned data shape: {data.shape}")
    
    return data


def clean_ghost_events(data: pd.DataFrame, data_config: dict, failed_records: list[dict]) -> pd.DataFrame:
    """
    Remove ghost events (events with missing type.name) from the main dataset.

    Args:
        data(pd.DataFrame): The dataframe to clean
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
        failed_records(list[dict]): list of dictionaries of failed records
    
    Returns:
        tuple:
            data(pd.DataFrame): cleaned data
    """

    file_name = data_config.get("file_name", "unknown_file")
    logging.info(f"Starting ghost event cleaning for {file_name}")

    if not failed_records:
        logging.info("[GHOST EVENT] No ghost events found. No cleaning required.")
        return data

    try:
        # JSON-normalize to flatten nested structures
        data_list = data.to_dict(orient="records")

        data = pd.json_normalize(data_list)
        print(data.shape)

        # Convert failed_records to DataFrame for easier handling
        failed_df = pd.DataFrame(failed_records)
        logging.info(f"[GHOST EVENT] Converted failed_records to DataFrame. Shape: {failed_df.shape}")

        if "id" not in failed_df.columns:
            logging.warning("[GHOST EVENT] Failed records do not contain 'id'. Cannot clean ghost events without identifier.")
            return data

        # Get all unique ghost event IDs
        ghost_ids = failed_df["id"].unique()
        logging.info(f"[GHOST EVENT] Found {len(ghost_ids)} ghost event(s) to remove from {file_name}")

        # Remove ghost events from main data
        initial_shape = data.shape
        data = data[~data["id"].isin(ghost_ids)]
        logging.info(f"[GHOST EVENT] Removed {initial_shape[0] - data.shape[0]} ghost event(s). Cleaned data shape: {data.shape}")

    except Exception as e:
        logging.error(f"[GHOST EVENT] Error during ghost event cleaning for {file_name}: {e}")

    return data
