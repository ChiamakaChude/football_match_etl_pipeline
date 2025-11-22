import logging
import pandas as pd
import numpy as np
import os

#from config import LOGS_DIR


def validate_schema(data : list, data_config : dict) -> tuple[bool, list[dict]]:

    """
    Validate the presence and completeness of required fields in the dataset

    This function checks whether each record (JSON object) in the dataset contains
    all required fields and ensures that none of those fields are empty or missing
    It returns both a validation status and detailed list of records that failed validation.

    Args:
        data(list): A list of dictionaries representing the extracted JSON data.
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields

    Returns:
        tuple:
            is_valid(bool): True if all records contain the required fields and no empty values
            invalid_records(list): A list of dictionaries containing validation issues
                Each dictionary includes:
                {
                    'record_index': <int>,
                    'missing_fields': <list>,
                    'empty_fields': <list>
                }
    """
    # Assume valid until otherwise
    is_valid = True
    invalid_records = []
    file_name = data_config.get("file_name", "unknown_file")

    # Required fields used to check field existence in the data
    required_field = data_config.get("required_fields", [])
    
    try:

        # Log the start of schema validation
        logging.info(f"Starting schema validation for {file_name} ...")

        # Enumerate to track the index of invalid entries for easier debugging
        for index, item in enumerate(data):
            
            # Check for missing fields in each record
            missing_fields = [field for field in required_field if field not in item] 

            # Check for empty fields in each record
            empty_fields = [field for field in required_field if not item.get(field)]
            
            # If missing or empty fields are found, mark as invalid
            if missing_fields or empty_fields:
                is_valid = False
                invalid_records.append({
                    "record_index": index,
                    "missing_fields": missing_fields,
                    "empty_fields": empty_fields
                })

    except Exception as e:
        logging.error(f"Error during schema validation for {file_name}: {e}")
    
    # Log completion status for transparency
    logging.info(f"Schema validation complete for {file_name}. Valid: {is_valid}")
    return is_valid, invalid_records


def validate_types(data: pd.DataFrame, data_config : dict) -> tuple[bool, list[dict]]:

    """
    Validate that each column in the Dataframe matches its expected data type

    This function compares the actual type of each column in the dataframe with the 
    expected type provided in a schema dictionary. It also verifies that all required 
    columns exist. If discrepancies are found, they are logged for traceability, and the
    function returns a validation flag along with the original dataframe.

    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all columns have the correct data type and exist
            data(list[dict]): list of dict of columns with expected types
    """

    # Assume valid until otherwise
    is_valid = True
    issues = []
    invalid_types = []
    file_name = data_config.get("file_name", "unknown_file")
    expected_types = data_config.get("data_types", {})
    data = pd.DataFrame(data)

    try:

        # Log the start of data type validation
        logging.info("Starting data type checks...")
        logging.info(f"Checking {file_name} table...")

        # Loop through the schema definition
        for col, expected in expected_types.items():
            # Check if column is missing
            '''if col not in data.columns:
                issues.append(f"Missing column: {col}")
                logging.info(f"Missing column: {col}")
                is_valid = False
                continue'''

            # Drop NA values for cleaner type checking
            series = data[col].dropna()

            # Handling datetime columns differently (pandas stores them as np.datetime)
            if expected == "datetime64[ns]":
                if not np.issubdtype(series.dtype, np.datetime64):
                    issues.append(f"{col}: expected datetime, got {series.dtype}")
                    logging.warning(f"{col}: expected datetime, got {series.dtype}")
                    invalid_types.append({col : expected})
                    is_valid = False
            
            # For other python native types
            else:
                inconsistent_count = series.apply(lambda x: not isinstance(x, expected)).sum()
                if inconsistent_count > 0:
                    issues.append(f"{col}: {inconsistent_count} inconsistent type(s) found. Expected {expected.__name__}, got {series.dtype}")
                    logging.warning(f"{col}: {inconsistent_count} inconsistent type(s) found Expected {expected.__name__} got {series.dtype}")
                    invalid_types.append({col : expected})
                    is_valid = False

        # Log overall validation result
        if is_valid:
            logging.info(f"Data type validation completed for {file_name}, Valid: {is_valid}")
        else:
            logging.info(f"Data type validation completed for {file_name}, Valid: {is_valid}")

    except Exception as e:
        logging.error(f"Error during type validation for {file_name}: {e}")

        return False, invalid_types

    return is_valid, invalid_types


def uniqueness_check(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    This function Checks for duplicate IDs in data.
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all IDs are unique
            data(list[dict]): list of dictionaries of repeated record
    """
    failed_records = []
    is_valid = True
    file_name = data_config.get("file_name", "unknown_file")
    data = pd.DataFrame(data)
    try:
        logging.info(f"Starting uniqueness validation for {file_name}")
        # Find duplicate IDs
        duplicate_ids = data['id'].value_counts()[lambda x: x > 1].index

        if len(duplicate_ids) > 0:
            failed_df = data[data['id'].isin(duplicate_ids)]
            failed_records = failed_df.to_dict(orient="records") 
            logging.warning(f"Found {len(duplicate_ids)} duplicated ids")
            is_valid = False
        else:
            logging.info("No duplicates found in events data")
            failed_records = []  # empty dataframe
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occured in uniqueness validation: {e}")
        # Return failure and empty dataframe if exception
        return False, []
    
def check_timestamps(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    This function Check completeness of timestamps in each data record.
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all timestamps have values
            data(list[dict]): list of dictionaries of records with empty timestamps
    """
    failed_records = []
    file_name = data_config.get("file_name", "unknown_file")
    data = pd.DataFrame(data)  # ensure it's a DataFrame

    try:
        logging.info(f"Starting timestamp completeness validation for {file_name}")

        # Find rows with missing timestamps
        missing_ts_rows = data[data["timestamp"].isna()]
        missing_count = len(missing_ts_rows)

        if missing_count > 0:
            logging.warning(f"{missing_count} events are missing timestamps.")
            failed_records = missing_ts_rows.to_dict(orient="records")  # convert df to list of dicts
            is_valid = False
        else:
            logging.info("All events have timestamps.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in timestamp validation: {e}")
        return False, []  # return False and empty list if exception


def check_event_types(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    This function checks if all events have a valid type.name (event type).
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all records have valid event type
            data(list[dict]): list of dictionaries of records with empty event types
    """
    failed_records = []
    data = pd.json_normalize(data)
    file_name = data_config.get("file_name", "unknown_file")

    try:
        logging.info(f"Starting event type validation for {file_name}")
        # Find rows with missing type.name
        missing_type_rows = data[data["type.name"].isna()]
        missing_count = len(missing_type_rows)

        if missing_count > 0:
            logging.warning(
                f"{missing_count} events are missing type.name. IDs: {missing_type_rows['id'].tolist()}"
            )
            failed_records = missing_type_rows.to_dict(orient="records")  # convert dataframe to list of dicts
            is_valid = False
        else:
            logging.info("All events have event types.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in event type completeness validation: {e}")
        failed_records.append({"error": e})
        return False, failed_records  # return False and empty list if exception


def check_players_in_player_required_events(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    This function checks if all event types that require a player have players.
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all player required fields have players
            data(list[dict]): list of dictionaries of records where player required fields have no players
    """
    failed_records = []
    data = pd.json_normalize(data)
    file_name = data_config.get("file_name", "unknown_file")

    try:
        logging.info(f"Starting validation to check completeness for players in player-required events in {file_name}")
        TEAM_EVENTS = {
            "Camera On", "Half Start", "Half End", "Starting XI",
            "Tactical Shift", "Referee Ball-Drop", "Injury Stoppage"
        }

        # Identify events where player is required but missing
        missing_player = data[
            data["type.name"].notna() &                 # only consider rows with a type
            ~data["type.name"].isin(TEAM_EVENTS) &     # exclude team-only events
            data["player.id"].isna()                   # player is missing
        ]

        if len(missing_player) > 0:
            logging.warning(
                f"{len(missing_player)} events are missing a player in player-required events. IDs: {missing_player['id'].tolist()}"
            )
            failed_records = missing_player.to_dict(orient="records")
            is_valid = False
        else:
            logging.info("All player-required events have players.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in player-required events validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records

    
def check_location_in_location_required_events(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    This function checks if all event types that require a location have locations.
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all records requiring locations have locations
            data(list[dict]): list of dictionaries records requiring locations with no location
    """
    failed_records = []
    data = pd.json_normalize(data)
    file_name = data_config.get("file_name", "unknown_file")

    try:
        logging.info(f"Starting validation to check completeness for location in location-required events in {file_name}")

        NO_LOCATION_EVENTS = {
            "Camera On", "Half Start", "Half End", "Starting XI",
            "Tactical Shift", "Referee Ball-Drop", "Injury Stoppage",
            "Player On", "Player Off", "Substitution"
        }

        # Identify events where location is required but missing
        missing_location = data[
            data["type.name"].notna() &                  # only rows with valid type
            ~data["type.name"].isin(NO_LOCATION_EVENTS) &  # only events that require a location
            data["location"].isna()                     # missing location
        ]

        if len(missing_location) > 0:
            logging.warning(
                f"{len(missing_location)} events are missing location in location-required events. IDs: {missing_location['id'].tolist()}"
            )
            failed_records = missing_location.to_dict(orient="records")
            is_valid = False
        else:
            logging.info("All location-required events have locations.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in location-required events validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records

def check_coordinates(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    Check if all event coordinates are within valid StatsBomb pitch dimensions.
    Pitch dimensions: X 0-120, Y 0-80 #Source: https://blogarchive.statsbomb.com/articles/soccer/doing-more-with-statsbomb-data-in-r/
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all coordinates are within the right range
            data(list[dict]): list of dictionaries of records with coordinates that are not within the right range
    """
    failed_records = []
    file_name = data_config.get("file_name", "unknown_file")
    data = pd.DataFrame(data)

    try:
        logging.info(f"Starting coordinate validation for {file_name}")

        # Only consider rows where location is a proper list
        valid_location_rows = data[data["location"].apply(lambda x: isinstance(x, list))]

        # Identify invalid coordinates
        invalid_coords = valid_location_rows[
            (valid_location_rows["location"].apply(lambda x: x[0] < 0 or x[0] > 120)) |
            (valid_location_rows["location"].apply(lambda x: x[1] < 0 or x[1] > 80))
        ]

        if len(invalid_coords) > 0:
            logging.warning(
                f"{len(invalid_coords)} events have invalid coordinates. IDs: {invalid_coords['id'].tolist()}"
            )
            failed_records = invalid_coords.to_dict(orient="records")
            is_valid = False
        else:
            logging.info("All events have valid coordinates.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in coordinate validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records


def check_minutes(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    Check if event minute values are within sensible ranges:
    - 1st half: 0-60 (including added time)
    - 2nd half: 45-105 (including added time)
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields

    Returns:
        tuple:
            is_valid (bool): True if all minutes are valid
            failed_records (list[dict]): Events with invalid minutes
    """
    failed_records = []
    file_name = data_config.get("file_name", "unknown_file")
    data = pd.DataFrame(data)

    try:
        logging.info(f"Starting minute validation for {file_name}")

        invalid_minutes = data[
            ((data["period"] == 1) & ((data["minute"] < 0) | (data["minute"] > 60))) |
            ((data["period"] == 2) & ((data["minute"] < 45) | (data["minute"] > 105)))
        ]

        if len(invalid_minutes) > 0:
            logging.warning(
                f"{len(invalid_minutes)} events have invalid minute values. IDs: {invalid_minutes['id'].tolist()}"
            )
            failed_records = invalid_minutes.to_dict(orient="records")
            is_valid = False
        else:
            logging.info("All events have valid minute values.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in minute validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records

def check_kickoff(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    Check if each match starts with a kick-off event (Half Start or Kick-off).
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields

    Returns:
        tuple
            is_valid (bool): True if all matches start with kick-off
            failed_records (list[dict]): Matches where the first event is not kick-off
    """
    failed_records = []
    file_name = data_config.get("file_name", "unknown_file")
    data = pd.json_normalize(data)

    try:
        logging.info(f"Starting kick-off validation for {file_name}")

        # Sort events to get the first event per match
        first_events = data.sort_values(["match_id", "period", "timestamp"]).groupby("match_id").first().reset_index()

        # Check if first event is a kick-off
        kickoff_events = ["Half Start*", "Kick-off"] 
        invalid_kickoff = first_events[~first_events["type.name"].isin(kickoff_events)]

        if len(invalid_kickoff) > 0:
            logging.warning(
                f"{len(invalid_kickoff)} matches do not start with a kick-off. Match IDs: {invalid_kickoff['match_id'].tolist()}"
            )
            failed_records = invalid_kickoff.to_dict(orient="records")
            is_valid = False
        else:
            logging.info("All matches start with a valid kick-off event.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in kick-off validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records

def check_invalid_shots(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    Check if all Shot events have required nested data: xG and end location.
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all shots have xG and end loction
            data(list[dict]): list of dictionaries of records that dont have xG or end location
    """
    failed_records = []
    file_name = data_config.get("file_name", "unknown_file")
    data = pd.json_normalize(data)

    try:
        logging.info(f"Starting shot validation for {file_name}")

        invalid_shots = data[
            (data["type.name"] == "Shot") &
            (data["shot.statsbomb_xg"].isna() | data["shot.end_location"].isna())
        ]

        if len(invalid_shots) > 0:
            logging.warning(
                f"{len(invalid_shots)} shots missing xG or end location."
            )
            failed_records = invalid_shots.to_dict(orient="records")
            is_valid = False
        else:
            logging.info("All shots have xg and end location.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in shot validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records


def check_invalid_passes(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    Check if all Pass events have required nested data: recipient and end location.
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all passes have end location and recipient 
            data(list[dict]): list of dictionaries of passes without end location or recipient
    """
    failed_records = []
    file_name = data_config.get("file_name", "unknown_file")
    data = pd.json_normalize(data)

    try:
        logging.info(f"Starting pass validation for {file_name}")

        invalid_passes = data[
            (data["type.name"] == "Pass") &
            (data["pass.recipient.id"].isna() | data["pass.end_location"].isna())
        ]

        if len(invalid_passes) > 0:
            logging.warning(
                f"{len(invalid_passes)} passes missing recipient or end location."
            )
            failed_records = invalid_passes.to_dict(orient="records")
            is_valid = False
        else:
            logging.info("All passes have required nested data.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in pass validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records


def check_two_teams(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    Check that there are exactly 2 teams per match.
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all matches have exactly 2 teams
            data(list[dict]): list of dictionaries matches that dont have exactly 2 teams
    """
    failed_records = []
    file_name = data_config.get("file_name", "unknown_file")
    data = pd.json_normalize(data)

    try:
        logging.info(f"Starting two-team validation for {file_name}")

        teams_per_match = data.groupby("match_id")["team.id"].nunique()
        invalid_matches = teams_per_match[teams_per_match != 2]

        if len(invalid_matches) > 0:
            logging.warning(f"{len(invalid_matches)} matches do not have exactly 2 teams.")
            # Create a list of dicts with match_id and number of teams
            failed_records = [{"match_id": match_id, "team_count": count} 
                              for match_id, count in invalid_matches.items()]
            is_valid = False
        else:
            logging.info("All matches have exactly 2 teams.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error occurred in two-team validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records

def check_missing_player_info(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    Check if every player has an ID, name, and jersey number.
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all players have unique ID and jersey number
            data(list[dict]): list of dictionaries of players that dont have unique id or jersey number
    """
    failed_records = []
    file_name = data_config.get("file_name", "unknown_file")

    try:
        logging.info(f"Checking missing player info for {file_name}")

        lineups_data = pd.json_normalize(
        data, 
        record_path='lineup', 
        meta=['team_id', 'team_name', 'match_id', 'match_date'], 
        errors='ignore'
    )

        missing_info = lineups_data[
            lineups_data["player_id"].isna() |
            lineups_data["player_name"].isna() |
            lineups_data["jersey_number"].isna()
        ]

        if len(missing_info) > 0:
            logging.warning(f"{len(missing_info)} players are missing required info.")
            failed_records = missing_info.to_dict(orient="records")
            is_valid = False
        else:
            logging.info("All players have required info.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error in missing player info validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records

def check_invalid_positions(data: pd.DataFrame, data_config: dict) -> tuple[bool, list[dict]]:
    """
    Check that every player has at least one valid position entry.
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all positions are valid
            data(list[dict]): list of dictionaries of records with invalid positions
    """
    failed_records = []
    file_name = data_config.get("file_name", "unknown_file")

    # Define valid position IDs based on provided statsbomb metadata
    valid_position_ids = list(range(1, 26))

    try:
        logging.info(f"Checking invalid positions for {file_name}")

        lineups_data = pd.json_normalize(
                data, 
                record_path='lineup', 
                meta=['team_id', 'team_name', 'match_id', 'match_date'], 
                errors='ignore'
            )
        
        # Flatten nested 'positions' per player
        positions_data = pd.json_normalize(
            lineups_data.to_dict(orient='records'),
            record_path='positions',
            meta=['player_id', 'player_name', 'team_id', 'team_name', 'match_id', 'match_date'],
            errors='ignore'
        )

        invalid_positions = positions_data[
            positions_data["position_id"].isna() |  # missing position
            ~positions_data["position_id"].isin(valid_position_ids)  # invalid IDs
        ]

        if len(invalid_positions) > 0:
            logging.warning(f"{len(invalid_positions)} players have invalid or missing positions.")
            failed_records = invalid_positions.to_dict(orient="records")
            is_valid = False
        else:
            logging.info("All positions are valid.")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error in invalid positions validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records
    

def check_match_id_and_date(raw_lineup_data: list, raw_events_data: list) -> tuple[bool, list[dict]]:
    """
    Compare match IDs and dates between lineups and events datasets to detect mismatches.

    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all match ID and date are consistent between files
            data(list[dict]): list of dictionaries of inconsistent match ID and date and the dataset inconsistency is found
    """
    lineup_data = pd.DataFrame(raw_lineup_data)
    events_data = pd.json_normalize(raw_events_data)
    failed_records = []
    try:
        logging.info("Checking match ID and date consistency")

        is_valid = True

        # Get unique match ID and date pairs
        lineup_pairs = set(zip(lineup_data["match_id"], lineup_data["match_date"]))
        event_pairs = set(zip(events_data["match_id"], events_data["match_date"]))

        # Find mismatches
        missing_in_events = lineup_pairs - event_pairs
        missing_in_lineups = event_pairs - lineup_pairs

        # Record mismatches as dicts
        for mid, date in missing_in_events:
            failed_records.append({
                "dataset_missing": "events",
                "match_id": mid,
                "match_date": date
            })

        for mid, date in missing_in_lineups:
            failed_records.append({
                "dataset_missing": "lineups",
                "match_id": mid,
                "match_date": date
            })

        if failed_records:
            logging.warning(f"Found {len(failed_records)} match ID/date inconsistencies.")
            is_valid = False
        else:
            logging.info("All match IDs and dates are consistent across datasets.")

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Error in match ID/date consistency validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records

def check_player_id(raw_lineup_data: list, raw_events_data: list) -> tuple[bool, list[dict]]:
    """
    Compare player IDs between lineups and events to find discrepancies.

    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all player IDs are consistent between files
            data(list[dict]): list of dictionaries of dataset and missing player ID
    """
    failed_records = []
    try:
        logging.info("Starting player ID consistency check...")

        events_data = pd.json_normalize(raw_events_data)

        # Flatten the 'lineup' column from nested list of dicts
        df_lineup = pd.json_normalize(
            raw_lineup_data, 
            record_path='lineup', 
            meta=['team_id', 'team_name', 'match_id', 'match_date'], 
            errors='ignore'
        )

        # Flatten nested 'positions' per player and keep relevant metadata
        df_positions = pd.json_normalize(
            df_lineup.to_dict(orient='records'),
            record_path='positions',
            meta=['player_id', 'player_name', 'team_id', 'match_id', 'match_date', 'team_name'],
            errors='ignore'
        )

        # Filter events that contain lineup info
        df_players_events = events_data[events_data["player.id"].notna()]

        # Create sets of player IDs for comparison
        lineup_player_ids = set(df_positions["player_id"])
        event_player_ids = set(df_players_events["player.id"].dropna())

        # Find players present in events but missing from lineups
        for pid in event_player_ids - lineup_player_ids:
            failed_records.append({
                "missing_in": "lineups",
                "player_id": pid
            })

        # Find players present in lineups but missing from events
        for pid in lineup_player_ids - event_player_ids:
            failed_records.append({
                "missing_in": "events",
                "player_id": pid
            })

        if failed_records:
            logging.warning(f"Found {len(failed_records)} player ID inconsistencies")
            is_valid = False
        else:
            logging.info("All player IDs are consistent between lineups and events")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Unexpected error in player ID cross file validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records


def check_teams(raw_lineup_data: list, raw_events_data: list) -> tuple[bool, list[dict]]:
    """
    Compare team IDs between lineup and event datasets to find discrepancies.

    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all teams match between both files
            data(list[dict]): list of dictionaries team IDs and the dataset they are missing from
    """
    failed_records = []
    try:
        logging.info("Starting team ID consistency...")

        lineup_data = pd.DataFrame(raw_lineup_data)
        events_data = pd.json_normalize(raw_events_data)

        # Extract unique team IDs from lineup and event data
        lineup_teams = set(lineup_data["team_id"])
        event_teams = set(events_data["team.id"].dropna())

        # Find teams present in events but missing in lineups
        for team_id in event_teams - lineup_teams:
            failed_records.append({
                "missing_in": "lineups",
                "team_id": team_id
            })

        if failed_records:
            logging.warning(f"Found {len(failed_records)} team ID inconsistencies")
            is_valid = False
        else:
            logging.info("All team IDs are consistent between lineups and events")
            is_valid = True

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Unexpected error in team ID cross file validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records

def check_formations(raw_lineup_data: pd.DataFrame, raw_events_data: pd.DataFrame) -> tuple[bool, list[dict]]:
    """
    Compare formation reason, timestamp, formation between lineup and event datasets
    to find discrepancies.

    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all formations are consistent
            data(list[dict]): list of dictionaries of formations and dataset they are missing from
    """
    failed_records = []
    try:
        logging.info(f"Starting formations file consistency check...")
        events_data = pd.json_normalize(raw_events_data)

        df_formations = pd.json_normalize(
            raw_lineup_data,
            record_path='formations',
            meta=['team_id', 'team_name', 'match_id', 'match_date'],
            errors='ignore'
        )

        # Extract formations from events
        events = events_data.loc[events_data["tactics.formation"].notna(), [
            "tactics.formation", "type.name", "timestamp", "team.id", "team.name", "match_id"
        ]].copy()

        events = events.rename(columns={
            "tactics.formation": "formation",
            "type.name": "reason",
            "team.id": "team_id",
            "team.name": "team_name"
        })

        # Extract formations from lineups
        lineups = df_formations.loc[df_formations["formation"].notna(), [
            "formation", "reason", "timestamp", "team_id", "team_name", "match_id"
        ]].copy()

        key_cols = ["match_id", "team_id", "formation", "reason", "timestamp"]

        events_set  = set(tuple(x) for x in events[key_cols].to_numpy())
        lineups_set = set(tuple(x) for x in lineups[key_cols].to_numpy())

        # Find missing formations
        missing_in_events  = lineups_set - events_set
        missing_in_lineups = events_set - lineups_set

        # Append missing formations to failed_records
        for rec in missing_in_events:
            failed_records.append({**dict(zip(key_cols, rec)), "missing_in": "events"})
        for rec in missing_in_lineups:
            failed_records.append({**dict(zip(key_cols, rec)), "missing_in": "lineups"})

        is_valid = len(failed_records) == 0

        if not is_valid:
            logging.warning(f"Found {len(failed_records)} formation inconsistencies")
        else:
            logging.info("All formations in lineups and events match")

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Unexpected error in formations cross-file validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records


def check_starting_xi(raw_lineup_data: pd.DataFrame, raw_events_data: pd.DataFrame) -> tuple[bool, list[dict]]:
    """
    Compare starting XI between lineup and event datasets to find discrepancies.
    
    Args:
        data(pd.DataFrame): The dataframe to validate
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            is_valid(bool): True if all players in Starting XI are consistent across datasets
            data(list[dict]): list of dictionaries of player_id, match_id and dataset they are missing from
    """
    failed_records = []
    try:
        logging.info("Starting starting 11 file cinsistency check...")
        lineup_data = pd.DataFrame(raw_lineup_data)
        events_data = pd.json_normalize(raw_events_data)

        logging.info("Normalizing lineup data...")
        # Flatten the 'lineup' column
        df_lineup = pd.json_normalize(
            raw_lineup_data,
            record_path='lineup',
            meta=['team_id', 'team_name', 'match_id', 'match_date'],
            errors='ignore'
        )

        logging.info("Normalizing positions data...")
        df_positions = pd.json_normalize(
            df_lineup.to_dict(orient='records'),
            record_path='positions',
            meta=['player_id', 'player_name', 'team_id', 'match_id', "match_date", "team_name"],
            errors='ignore'
        )

        df_starting11_lineups = df_positions.loc[
            df_positions["start_reason"] == "Starting XI",
            ["player_id", "start_reason", "match_id"]
        ]

        # Extract starting XI from events
        df_start = events_data[events_data["type.name"] == "Starting XI"].copy()
        df_exp = df_start.explode("tactics.lineup")
        players = pd.json_normalize(df_exp["tactics.lineup"])
        df_starting11_events = pd.concat(
            [df_exp[["match_id", "type.name"]].reset_index(drop=True), players],
            axis=1
        )

        # Compare sets
        starting_lineups = set(zip(df_starting11_lineups["player_id"], df_starting11_lineups["match_id"]))
        starting_events = set(zip(df_starting11_events["player.id"], df_starting11_events["match_id"]))

        only_in_lineups = starting_lineups - starting_events
        only_in_events = starting_events - starting_lineups

        # Add discrepancies to failed_records
        for rec in only_in_lineups:
            failed_records.append({"player_id": rec[0], "match_id": rec[1], "missing_in": "events"})
        for rec in only_in_events:
            failed_records.append({"player_id": rec[0], "match_id": rec[1], "missing_in": "lineups"})

        is_valid = len(failed_records) == 0

        if is_valid:
            logging.info("Starting XI consistent across events and lineups data")
        else:
            logging.warning(f"Found {len(failed_records)} starting XI discrepancies")

        return is_valid, failed_records

    except Exception as e:
        logging.error(f"Unexpected error in Starting XI cross-file validation: {e}")
        failed_records.append({"error": str(e)})
        return False, failed_records
