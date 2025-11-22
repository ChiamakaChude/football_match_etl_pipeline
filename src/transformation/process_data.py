from src.validation.run_all_validations import run_all_validations
from src.transformation.lineups.clean_lineups import clean_lineups
from src.transformation.events.clean_events import clean_events
from src.transformation.lineups.transform_lineups_data import transform_lineups_data
from src.transformation.events.transform_events_data import transform_events
import pandas as pd



def process_data(lineups_data, events_data, lineups_config, events_config):

    """
    This function runs all validations, cleans the data, and flattens into DataFrames.
    Args:
        lineups_data(pd.DataFrame): lineup data
        events_data(pd.DataFrame): events data
        lineups_config(dict): Dictionary with configurations for the lineups dataset e.g file_name, file_path, required_fields
        events_config(dict): Dictionary with configurations for the events dataset e.g file_name, file_path, required_fields
    
    Returns:
        tuple:
            df_lineup(pd.DataFrame): transformed from lineups data
            df_positions(pd.DataFrame): transformed from lineups data
            df_events(pd.DataFrame): transformed from lineups data
            df_formations(pd.DataFrame): transformed from lineups data
            df_events_data(pd.DataFrame): transfomred from events data
    """
    
    lineups_validation_results, events_validation_results, cross_file_consistency_validation_results = run_all_validations(lineups_data, events_data)
    
    
    
    cleaned_lineups_data = clean_lineups(lineups_data, lineups_config, lineups_validation_results)

    cleaned_events_data = clean_events(events_data, events_config, events_validation_results)

    df_lineup, df_positions, df_events, df_formations = transform_lineups_data(cleaned_lineups_data)

    df_events_data = transform_events(cleaned_events_data)


    return df_lineup, df_positions, df_events, df_formations, df_events_data

    

