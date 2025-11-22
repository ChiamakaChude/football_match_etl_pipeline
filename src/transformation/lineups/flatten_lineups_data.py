import logging
import pandas as pd


def flatten_lineups(data: pd.DataFrame) -> pd.DataFrame:
    """
    Flattens the 'lineup' section of a lineups data into a structured dataframe

    This function extracts player lineup information from the nested lineups data and returns it
    as a flat pandas dataframe

    Args:
        data(pd.DataFrame):  The lineups data
    
    Returns:
        pd.DataFrame: A flattened fataframe containing line ups
    """

    try:
        logging.info("Flattening lineup flattening...")

        df_lineup = pd.json_normalize(
            data.to_dict(orient="records"),  # convert DataFrame rows to list of dicts
            record_path="lineup",
            meta=["team_id", "team_name", "match_id", "match_date"],
            errors="ignore"
        )
                            
        if df_lineup.empty:
            logging.warning("Dataframe is empty")
        else:
            logging.info(f"Successfully flattened lineup data with {len(df_lineup)} records")
    
    except Exception as e:
        logging.info("Unexpected error occured while flattening lineup data")
        raise
    return df_lineup


def flatten_positions(df_lineup: pd.DataFrame) -> pd.DataFrame:

    """

    This function extracts player positions information from the flattened lineups data and returns it
    as a flat pandas dataframe

    Args:
        df_lineup(pd.DataFrame): The lineups data
    
    Returns:
        pd.DataFrame: A flattened fataframe containing player positions
    """

    try:
        logging.info("Flattening positions data...")

        df_positions = pd.json_normalize(
                df_lineup.to_dict(orient='records'),  # Convert dataframe to list of dicts
                record_path='positions',              # Path to nested list
                meta=['player_id', 'player_name', 'team_id', 'match_id', "match_date", "team_name"],  # Keep these from the root
                errors='ignore'                       # Ignore missing keys
            )
        
        if df_positions.empty:
            logging.warning("Dataframe is empty")
        else:
            logging.info(f"Successfully flattened positions data with {len(df_positions)} records")
    
    except Exception as e:
        logging.info("Unexpected error occured while flattening positions data")
        raise
    return df_positions

def flatten_events(data: pd.DataFrame) -> pd.DataFrame:

    """
    This function extracts player events information from the nested lineups data and returns it
    as a flat pandas dataframe

    Args:
        data(pd.DataFrame): The lineups data
    
    Returns:
        pd.DataFrame: A flattened dataframe containing positions
    """

    try:
        logging.info("Flattening positions data...")

        df_events = pd.json_normalize(
            data.to_dict(orient='records'),   # Convert each row to a dict
            record_path='events',
            meta=['team_id', 'team_name', 'match_id', 'match_date'],
            errors='ignore'
        )
        
        if df_events.empty:
            logging.warning("Dataframe is empty")
        else:
            logging.info(f"Successfully flattened events data with {len(df_events)} records")
    
    except Exception as e:
        logging.info("Unexpected error occured while flattening events data")
        raise
    return df_events


def flatten_formations(data: pd.DataFrame) -> pd.DataFrame:
    
    
    """
    This function extracts match formation information from the nested lineups data and returns it
    as a flat pandas dataframe

    Args:
        data(pd.DataFrame): The lineups data
    
    Returns:
        pd.DataFrame: A flattened fataframe containing formations
    """

    try:
        logging.info("Flattening lineup flattening...")

        df_formations = pd.json_normalize(
            data.to_dict(orient='records'),   #Convert DataFrame rows to list of dicts
            record_path='formations',
            meta=['team_id', 'team_name', 'match_id', 'match_date'],
            errors='ignore'
        )
        
        if df_formations.empty:
            logging.warning("Dataframe is empty")
        else:
            logging.info(f"Successfully flattened formations data with {len(df_formations)} records")
    
    except Exception as e:
        logging.info("Unexpected error occured while flattening formations data")
        raise
    return df_formations