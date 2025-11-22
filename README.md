# Football Match Data Processing

**Description:** Functions to process lineups and events JSON files. With data validation and cleaning.

**Key Features**
Data quality reporting
Configuration driven validation and cleaning
Modular architecture

**Pipeline Flow**
Extract data -> process data
            

# Project Structure

## main.py
Acts as the central controller of the data processing pipeline. It orchectrates data extraction, transformation and analysis.
It was designed for clarity, modularity, and extensibility so that it can be followed easily, modified or scaled.

  - **Pipeline Overview**
    1. **Extract** both `lineups` and `events` JSON files in parallel using `ThreadPoolExecutor` to speed up operations.
    2. **Process** checks data consistency across files, data integrity within each dataset, cleans, normalises nested JSON into flat tables, and transforms the data.
    3. **Run analysis scripts** runs tasks a-e

    ### **Design Rationale**
    - **Parallel Extraction:**  
    Using `ThreadPoolExecutor` speeds up I/O-bound operations, which is efficient for reading multiple large JSON files.

    - **Logging:**  
    Logging is centralized to both console and file output (`logs/pipeline.log`), providing full visibility of pipeline execution and error tracking.
    - **Scalability Considerations:**  
    In a production environment, this pipeline can be adapted for an orchestration tool to handle scheduling, retries, and task dependencies.

## config.py
**Purpose**
    - This file centralises all configuration settings for the data pipeline, ensuring modularity, maintainability, and easy reuse across different environments or datasets
    - It defines all project directory paths, stores data and validation specific configuration parameters such as file paths, required fields and expected data types for validation and processing.


## Ingestion Module (`src/ingestion/`)
### extract.py
**Purpose:**  
    Handles the extraction phase of the data pipeline — reading raw JSON files from disk, parsing them, and returning structured Python objects for validation and transformation.

**Responsibilities: `extract_json(data_config)`**
    - Reads events and lineups files from a local directory
    - Validates JSON structure and parseability
    - Handles errors

**Key Functions**
- `extract_json()` - loads the data


## Validation Module (`src/validation/`)

### validation_functions.py

**Purpose**: Central repository for all validation function definitions.

**Contains**:
- Schema and type validation functions shared by both datasets.
- Event validation functions (unique IDs, coordinates, player and location completeness),
- Lineups validation (valid positions, missing players),
- Cross file consistency (id consistency, starting XI, team consistency),


**Standard return format**
```python
{
    'is_valid': bool,               # pass/fail
    'failed_records': list[dict]    # records that failed validation
}
```

### events_validation.py
**Purpose**: Runs event specific validation checks (operates on events data only) as defined in the validation configuration

**Functions**
validate_schema - checks if the dataset has all required fields
validate_type - check if required field types are correct
uniqueness_check - checks if event IDs are unique
check_timestamps - checks if all events have timestamps
check_event_types - checks if all events have event types
check_players_in_player_required_events - checks if all events requiring players have players
check_location_in_location_required_events - checks if all events requiring locations have locations
check_coordinates - checks if location coordinates are within a resonable range
check_minutes - checks if minutes are within reasonable range
check_kickoff - checks if match starts with a kickoff
check_invalid_shots - checks shots that have no recepient
check_invalid_passes - checks passes that have no recepient
check_two_teams - check if events have only 2 teams per match

**Standard return format**
returns: list[dict]
Each dict corresponds to a validation rule executed and includes:
```python
    {
        'rule_name'      : str,
        'severity'       : str,
        'cleaning_action': function or '',
        'is_valid'       : bool,
        'failed_records' : list of invalid rows or metadata,
        'failure_count'  : int,
        'details'        : str (human-readable description of rule)
    }
```


### lineups_validation.py
**Purpose**: Runs lineup specific validation checks (operates on lineups data only) as defined in the validation configuration

**Functions**
check_missing_player_info
check_invalid_positions
check_match_id_and_date
check_player_id
check_teams
check_formations
check_starting_xi

**Standard return format**
returns: list[dict]
Each dict corresponds to a validation rule executed and includes:
```python
    {
        'rule_name'      : str,
        'severity'       : str,
        'cleaning_action': function or '',
        'is_valid'       : bool,
        'failed_records' : list of invalid rows or metadata,
        'failure_count'  : int,
        'details'        : str (human-readable description of rule)
    }
```

### cross_file_consistency_validation.py
**Purpose**: Runs data consistency validation checks (operates on both datasets simultaneously) as defined in the validation configuration

**Functions**
check_match_id_and_date - Check that match ID and date pairs are consistent
check_player_id - Check that player IDs are consistent
check_teams - Check that teams are consistent
check_formations - Check that formations are consistent
check_starting_xi - Checks that starting XI lineups are consistent

**Standard return format**
returns: list[dict]
Each dict corresponds to a validation rule executed and includes:
```python
    {
        'rule_name'      : str,
        'severity'       : str,
        'cleaning_action': function or '',
        'is_valid'       : bool,
        'failed_records' : list of invalid rows or metadata,
        'failure_count'  : int,
        'details'        : str (human-readable description of rule)
    }
```

### run_all_validations.py

**Purpose**: Central controller to run all validations

**Key Functions**
- `run_all_validations` - loads the data

**Returns**
lineups_validation_results,
events_validation_results,
cross_file_consistency_validation_results


## Transformation Module (`src/transformation/`)

### cleaning_functions.py

**Purpose**: Shared cleaning functions used across events and lineups data

**Standard input format**
```python
{
    data : pd.DataFrame or list        # data to be cleaned
    data_config: dict           # configurations for the dataset (file_name, required_fields, data_types)
    failed_records: list[dict]  # failed records to be cleaned, specific to the cleaning function
}
```


**Standard return format**
returns: DataFrame


### process_data.py

**Purpose**: Transformation and cleaning orchestrator

**Workflow**
- Receives validation results from the validation layer
- Routes to appropriate cleaning functions based on failures
- Coordinates flattening after cleaning
- Orchestrates transformation (derived fields)

**Key Function**
```python
    def process_data(lineups_data, events_data, validation_results)
    """Transforms raw data into analysis ready format
    Returns: cleaned and flattened dataframes
    """
```


### events/

#### clean_events.py

**Purpose**: Runs event specific cleaning

**Functions**
- clean_schema - removes invalid records (records that dont have all required fields)
- clean_types - converts fields with wrong types to the correct data type
- clean_duplicates - removes duplicated rows
- clean_ghost_events - removes events that have no event data


**Standard return format**
returns: data


#### transform_events_data.py

**Purpose**: Normalised cleaned events dataset to a flattened dataframe

**Features**
- Flatten dataset
- Convert location columns (lists) to individual columns e.g ([x,y,z] to x_location, y_location, z_location)



### lineups/

#### clean_lineups.py

**Purpose**: Runs lineup specific cleaning

**Functions**
- clean_schema - removes invalid records (records that dont have all required fields)
- clean_types - converts fields with wrong types to the correct data type


**Standard return format**
returns: data

#### flatten_lineups.py

**Purpose**: flattens nested into dataframes. Match ID, player ID, player name and match date were retained in each dataset for referential integrity.

**Functions**
- flatten_lineups() - flattens player lineups
- flatten_positions() - flatten player positions
- flatten_events() - flatten events data
- flatten_formations() - flatten team formation structure


#### transform_lineups_data.py

**Purpose**: Orchestrates the transformation phase for the lineups data.

Returns:
    Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]
        df_lineup      - flattened player lineup data
        df_positions   - flattened player positions data
        df_events      - flattened event data joined from same file
        df_formations  - flattened team formations data