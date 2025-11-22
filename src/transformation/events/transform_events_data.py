import os
import logging
import pandas as pd


def transform_events(data):
    """
    This function flattens the events data, and creates new columns x_location, y_location from location as location is a list([x,y,z])

    Args:
        data(pd.DataFrame): events data
    
    Returns:
        tuple:
            data(list[dict]): flattened data
    """
    
    try:
        # Convert DataFrame to list of dicts
        data_list = data.to_dict(orient='records')

        logging.info("Transforming events data")
        # json_normalize to flatten nested dicts
        df_flat = pd.json_normalize(data_list)

        # Extract x, y, z from location (z can be None if its missing)
        df_flat[['x_location', 'y_location', 'z_location']] = pd.DataFrame(
            df_flat['location'].apply(
                lambda x: [x[0], x[1], x[2]] if isinstance(x, (list, tuple)) and len(x) == 3 
                        else ([x[0], x[1], None] if isinstance(x, (list, tuple)) and len(x) == 2 
                                else [None, None, None])
            ).tolist(),
            index=df_flat.index
        )

        # Extract x, y, z from pass end location (z can be None if its missing)
        df_flat[['pass.x_end_location', 'pass.y_end_location', 'pass.z_end_location']] = pd.DataFrame(
            df_flat['pass.end_location'].apply(
                lambda x: [x[0], x[1], x[2]] if isinstance(x, (list, tuple)) and len(x) == 3 
                        else ([x[0], x[1], None] if isinstance(x, (list, tuple)) and len(x) == 2 
                                else [None, None, None])
            ).tolist(),
            index=df_flat.index
        )
        
        df_flat.drop(columns=['location', 'pass.end_location'], inplace=True)

        logging.info("Transformation complete")
        return df_flat 
        
    except Exception as e:
        logging.error(f"Error occured during transformation {e}") 
        return data  