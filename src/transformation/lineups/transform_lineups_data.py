import os
import logging
import pandas as pd
from src.transformation.lineups.flatten_lineups_data import flatten_lineups, flatten_positions, flatten_events, flatten_formations

def transform_lineups_data(data: pd.DataFrame) -> None:
    """
    This funtion orchestrates the transformation of the lineups data into flattened dataframes
    Args:
        data(pd.DataFrame): The dataframe to transform
    
    Returns:
        tuple:
            df_lineup(pd.DataFrame): transformed from lineups data
            df_positions(pd.DataFrame): transformed from lineups data
            df_events(pd.DataFrame): transformed from lineups data
            df_formations(pd.DataFrame): transformed from lineups data
    """

    logging.info("Transforming lineups data")

    df_lineup = flatten_lineups(data)

    df_positions = flatten_positions(df_lineup)

    df_events = flatten_events(data)

    df_formations = flatten_formations(data)


    return df_lineup, df_positions, df_events, df_formations