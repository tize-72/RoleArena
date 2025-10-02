import json
import re
import random
import os
from typing import Union, List, Dict, Any, Optional
import ipdb
import numpy as np

def set_simple_seed(seed=42):
    """Simple random seed setting function"""
    random.seed(seed)
    np.random.seed(seed)
    print(f"Random seed set to {seed}")


def read_json_file(file_path):
    """
    Read JSON file and return parsed Python object
    
    Parameters:
        file_path (str): Path to JSON file
        
    Returns:
        dict/list: Parsed JSON data (usually dictionary or list)
        
    Exceptions:
        FileNotFoundError: Raised when file does not exist
        json.JSONDecodeError: Raised when JSON format is invalid
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
        return data
    except FileNotFoundError:
        print(f"Error: File {file_path} not found")
        raise
    except json.JSONDecodeError as e:
        print(f"Error: JSON parsing failed - {str(e)}")
        raise
    except Exception as e:
        print(f"Unknown error occurred while reading JSON file: {str(e)}")
        raise

def read_jsonl_to_list(file_path):
    """
    Read JSONL file and parse each line as Python dictionary, return a list
    
    Args:
        file_path (str): JSONL file path
        
    Returns:
        list: List containing all JSON objects (each object corresponds to one line in the file)
        
    Raises:
        FileNotFoundError: If file does not exist
        json.JSONDecodeError: If JSON parsing fails for a line (skip the line and print warning)
    """
    data_list = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()  # Remove leading/trailing whitespace
                if not line:  # Skip empty lines
                    continue
                try:
                    json_obj = json.loads(line)
                    data_list.append(json_obj)
                except json.JSONDecodeError as e:
                    print(f"[Warning] Unable to parse JSON line: {line[:50]}... (Error: {e})")
                    
    except FileNotFoundError:
        raise FileNotFoundError(f"File does not exist: {file_path}")
    
    return data_list


def write_json_list_to_file(data_list, file_path, indent=2, ensure_ascii=False):
    """
    Write a list of JSON serializable objects to JSON file
    
    Args:
        data_list (list): List containing JSON serializable objects
        file_path (str): JSON file path to write to
        indent (int): Number of indentation spaces, None means no formatting (default 2)
        ensure_ascii (bool): Whether to escape non-ASCII characters (default False to preserve Chinese, etc.)
        
    Returns:
        bool: Whether writing was successful
        
    Raises:
        TypeError: If data_list contains non-JSON serializable objects
        IOError: If file writing fails
    """
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data_list, f, indent=indent, ensure_ascii=ensure_ascii)
        return True
    except TypeError as e:
        raise TypeError(f"Data contains non-JSON serializable objects: {e}")
    except IOError as e:
        raise IOError(f"File writing failed: {e}")


def format_agent_response(text):
    """
    Extract <action> and <response> tags, remove newline characters from content, and recombine into string
    
    Parameters:
        text (str): Original text containing tags
        
    Returns:
        str: Processed string (only contains <action> and <response> tags, content without newline characters)
    """
    # Extract <action> tag content and remove newline characters
    action_match = re.search(r'<action>(.*?)</action>', text, re.DOTALL)
    action_content = action_match.group(1).strip().replace('\n', ' ') if action_match else ""
    
    # Extract <response> tag content and remove newline characters
    response_match = re.search(r'<response>(.*?)</response>', text, re.DOTALL)
    response_content = response_match.group(1).strip().replace('\n', ' ') if response_match else ""
    
    # Recombine into string
    result = []
    if action_content:
        result.append(f"<action>{action_content}</action>")
    if response_content:
        result.append(f"<response>{response_content}</response>")
    
    return '\n'.join(result)  # Connect with newline (optional, can also use ' '.join() to make one line)

import random
import math
from itertools import combinations

def get_random_pairs(lst, n, k=2):
    """
    Randomly extract N non-repeating k-tuples (combinations) from list
    
    Parameters:
        lst (list): Input list
        n (int): Number of combinations to extract
        k (int): Number of elements in each combination, default is 3 (triples)
        
    Returns:
        list: List containing N random combinations, each combination contains k elements
        
    Exceptions:
        ValueError: If list length is insufficient or n value is too large
    """
    # Check input validity
    if len(lst) < k:
        raise ValueError(f"List length must be at least {k}")
    if n < 1:
        raise ValueError("n must be greater than 0")
    
    # Calculate maximum possible combinations
    max_possible_combinations = math.comb(len(lst), k)
    if n > max_possible_combinations:
        raise ValueError(f"List can only generate {max_possible_combinations} {k}-tuples, but {n} were requested")
    
    # Generate all possible k-tuple combinations
    all_combinations = list(combinations(range(len(lst)), k))
    
    # Randomly select N non-repeating combinations
    selected_combinations = random.sample(all_combinations, n)
    
    # Get corresponding element combinations based on indices
    result = [[lst[i] for i in comb] for comb in selected_combinations]
    
    return result


def edit_dict(sampled_data):
    data_list = []
    for item in sampled_data:
        data_list.append([{"role": "user", "content": item["instruction"]}, 
        {"role": "assistant", "content": item["output"]}])
        
    return data_list
        


def process_json_file(
    input_file: str,
    output_file: Optional[str] = None,
    sample_percent: Optional[float] = None,
    show_samples: Optional[int] = None,
    output_format: str = "json",
    is_edit = False
) -> Dict[str, Any]:
    """
    Process JSON or JSONL file, support statistics, sampling and data display
    
    Args:
        input_file (str): Input file path (.json or .jsonl)
        output_file (str, optional): Output file path
        sample_percent (float, optional): Sampling percentage (0-100)
        show_samples (int, optional): Number of random samples to display
        output_format (str): Output format, 'json' or 'jsonl'
    
    Returns:
        Dict[str, Any]: Dictionary containing statistical information and samples
    """
    
    # Check if file exists
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"Input file does not exist: {input_file}")
    
    # Determine file format
    if input_file.endswith('.json'):
        file_format = 'json'
    elif input_file.endswith('.jsonl'):
        file_format = 'jsonl'
    else:
        raise ValueError("Input file must be in .json or .jsonl format")
    
    # Read data
    data = []
    try:
        if file_format == 'json':
            with open(input_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # If JSON file contains object list
                if isinstance(data, list):
                    pass
                # If JSON file contains single object, put it in a list
                elif isinstance(data, dict):
                    data = [data]
                else:
                    raise ValueError("JSON file should contain objects or object lists")
        else:  # jsonl format
            with open(input_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if line.strip():  # Skip empty lines
                        data.append(json.loads(line))
    except Exception as e:
        raise ValueError(f"File reading failed: {str(e)}")
    
    # Statistical information
    total_count = len(data)
    result = {
        'total_count': total_count,
        'file_format': file_format,
        'sampled_data': None,
        'display_samples': None
    }
    
    # Random sampling
    if sample_percent is not None:
        if not 0 <= sample_percent <= 100:
            raise ValueError("Sampling percentage must be between 0-100")
        
        sample_size = max(1, int(total_count * sample_percent / 100))
        sampled_data = random.sample(data, sample_size)
        if is_edit:
            sampled_data = edit_dict(sampled_data)
        result['sample_size'] = sample_size
        result['sample_percent'] = sample_percent
        result['sampled_data'] = sampled_data
        
        # Save sampling results
        if output_file:
            os.makedirs(os.path.dirname(output_file) or '.', exist_ok=True)
            try:
                if output_format.lower() == 'json':
                    with open(output_file, 'w', encoding='utf-8') as f:
                        json.dump(sampled_data, f, ensure_ascii=False, indent=2)
                elif output_format.lower() == 'jsonl':
                    with open(output_file, 'w', encoding='utf-8') as f:
                        for item in sampled_data:
                            f.write(json.dumps(item, ensure_ascii=False) + '\n')
                else:
                    raise ValueError("Output format must be 'json' or 'jsonl'")
                
                result['output_file'] = output_file
                result['output_format'] = output_format
            except Exception as e:
                raise ValueError(f"File saving failed: {str(e)}")
    
    # Randomly display samples
    if show_samples is not None and show_samples > 0:
        display_count = min(show_samples, total_count)
        display_samples = random.sample(data, display_count)
        result['display_count'] = display_count
        result['display_samples'] = display_samples
        
        print(f"\nRandomly displaying {display_count} data entries:")
        print("-" * 50)
        for i, item in enumerate(display_samples, 1):
            print(f"Sample {i}:")
            print(json.dumps(item, ensure_ascii=False, indent=2))
            print("-" * 30)
    
    # Print statistical information
    print(f"\nFile statistics:")
    print(f"Total data entries: {total_count}")
    print(f"File format: {file_format}")
    if sample_percent is not None:
        print(f"Sampling percentage: {sample_percent}%")
        print(f"Sample size: {result.get('sample_size', 0)}")
        if output_file:
            print(f"Output file: {output_file}")
            print(f"Output format: {output_format}")
    
    return result

# Usage example
if __name__ == "__main__":
    

    conversation = [
        {"role": "system", "content": "[SYSTEM] This is a system message", "color": "gray"},
        {"role": "user", "content": "[USER] Hello!", "color": "blue"},
        {"role": "agent", "content": "[AGENT] Hello, I am AI assistant!", "color": "green"},
    ]

    html_conversation = []
    for msg in conversation:
        html_msg = f"<span style='color: {msg['color']};'>[{msg['role'].upper()}] {msg['content']}</span>"
        html_conversation.append({"role": msg["role"], "content": html_msg})

    with open("conversation.html.json", "w", encoding="utf-8") as f:
        json.dump({"format": "html", "conversation": html_conversation}, f, ensure_ascii=False, indent=2)

    with open("conversation.html.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    html_content = "<br>".join(msg["content"] for msg in data["conversation"])

    with open("conversation.html", "w", encoding="utf-8") as f:
        f.write(f"<html><body>{html_content}</body></html>")

    from rich import print

    print("[bold red]Red bold[/bold red]")
    print("[italic green]Green italic[/italic green]")
    print("[underline blue]Blue underline[/underline blue]")