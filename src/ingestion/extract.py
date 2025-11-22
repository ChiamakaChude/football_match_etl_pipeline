import json
import logging


def extract_json(data_config: dict) -> list:
    """
    Extract JSON objects from a line-delimited JSON file.

    This function reads '.json' files line by line, parses each line as a JSON object,
    and returns a list of valid JSON records. It inclused error handling for malformed JSON,
    missing files, empty files, and permission issues, with logging at each stage.

    Args:
        data_config(dict): Dictionary with configurations for the dataset e.g file_name, file_path, required_fields

    Returns:
        list: A list of parsed JSON objects (dictionaries)

    Raises:
        FileNotFoudError: If the file cannot be found
        json.JSONDecodeError: If the file contains invalid JSON
        PermissionError: If access to the file is denied
        Exception: For other unextected errors during extraction
    """
    
    try:
        file_path = data_config["file_path"]
        file_name = data_config["file_name"]

        logging.info(f"Starting data extraction for {file_name}...")

        # Read raw content first
        with open(file_path, "r", encoding="utf-8-sig") as f:
            raw = f.read().strip()

        # Detect JSON list by first non-empty char
        if raw.startswith("["):
            data = read_list(file_name, raw)
            return data
        
        data = read_json(file_path, file_name)

        if not data:
            logging.warning(f"File {file_name} is empty")
        else:
            logging.info(f"Successfully extracted {len(data)} records from {file_name}")

        return data

    # Handle specific known errors and log them
    except FileNotFoundError:
        logging.error(f"File not found: {file_name}")
        raise
    except json.JSONDecodeError as e:
        logging.error(f"Malformed JSON in {file_name}: {e}")
        raise
    except PermissionError as e:
        logging.error(f"Permission denied for {file_name}: {e}")
        raise

    # Catch other unexpected errors
    except Exception as e:
        logging.error(f"Unexpected error while loading {file_name}: {e}")
        raise


def read_list(file_name, raw):
    logging.info(f"{file_name}: Detected JSON list format.")
    try:
        data = json.loads(raw)
        if not isinstance(data, list):
            logging.error(f"{file_name}: Expected a JSON list but got {type(data)}")
            return []
        logging.info(f"Successfully extracted {len(data)} records from {file_name}")
        return data
    except json.JSONDecodeError as e:
        logging.error(f"{file_name}: Failed to parse JSON list. {e}")
        # fallback to line-delimited mode
        logging.warning(f"{file_name}: Falling back to line-delimited JSON parsing.")

def read_json(file_path, file_name):
    logging.info(f"{file_name}: Treating as line-delimited JSON.")
    data = []

    with open(file_path, "r", encoding="utf-8-sig") as f:
        for i, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                data.append(obj)
            except json.JSONDecodeError:
                logging.error(f"JSONDecodeError in {file_name} line {i}")
                continue

    logging.info(f"Extracted {len(data)} records from {file_name} (line-delimited mode).")
    return data