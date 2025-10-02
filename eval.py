from utils import eval_prompt
import ipdb
import argparse
from pathlib import Path
import yaml
import os
import json
import random
from typing import Optional, Dict, Any, List
import ipdb
import json
import os
from string import Template
import re
import openai
import json
import random
from typing import List, Dict, Any
import sys
from config.mapping import model_config

# Used to generate profile
class LLM_generate(object):
    
    def __init__(self, model_in=None, config=None):
        self.model_in = model_in
        self.base_url = model_config["openai"][self.model_in]["base_url"]
        self.api_key = model_config["openai"][self.model_in]["headers"]["api_key"]
        self.client = openai.Client(base_url=self.base_url, api_key=self.api_key)

    def chat(self, content, json_schema=None):
        self.history = content
        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=self.history,
            temperature=0.6,
            max_tokens=8096,
            response_format={
            "type": "json_schema",
            "json_schema": {"name": "foo", "schema": json.loads(json_schema)},
            } if json_schema else None,
        )
        # Extract content
        answer = response.choices[0].message.content
        print(answer)

        return answer


def extract_and_parse_json(response):
    """Extract and parse JSON from response containing prefix text"""
    
    # Method 1: Use regular expression to extract JSON part
    json_match = re.search(r'\{.*\}', response, re.DOTALL)
    if json_match:
        json_str = json_match.group(0)
        try:
            return json_str
        except json.JSONDecodeError as e:
            print("JSON parsing error:", e)
            print("Extracted JSON string:", repr(json_str))
            return {}
    else:
        print("No JSON content found")
        print("Original response:", response)
        return {}
    
def parse_simple_keyvalue(text):
    """Parse simple key-value format"""
    result = {}
    
    # Match "key": value pattern
    pattern = r'"([^"]+)"\s*:\s*("[^"]*"|true|false|null|\d+\.?\d*)'
    matches = re.findall(pattern, text)
    
    for key, value in matches:
        # Process string values
        if value.startswith('"') and value.endswith('"'):
            result[key] = value[1:-1]
        # Process boolean values and null
        elif value == 'true':
            result[key] = True
        elif value == 'false':
            result[key] = False
        elif value == 'null':
            result[key] = None
        # Process numbers
        elif '.' in value:
            result[key] = float(value)
        else:
            result[key] = int(value)
    
    return result if result else None

def safe_json_parse(json_str, default=None):
    """
    Safely parse JSON, automatically fix common format errors
    
    Args:
        json_str: JSON string to parse
        default: Default value to return when parsing fails
    
    Returns:
        Parsed JSON object or default value
    """
    if not json_str or not isinstance(json_str, str):
        return default
    
    # First try direct parsing
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        print(f"Error position: line {e.lineno} character {e.colno}")
        print(f"Error segment: ...{json_str[max(0, e.pos-50):e.pos+50]}...")
    
    # Try to fix common errors
    try:
        # Fix 1: Handle missing commas
        fixed_json = re.sub(r'("[^"]*")\s*("[^"]*")', r'\1,\2', json_str)
        
        # Fix 2: Handle single quotes (JSON should use double quotes)
        fixed_json = fixed_json.replace("'", '"')
        
        # Fix 3: Handle trailing extra commas
        fixed_json = re.sub(r',\s*}', '}', fixed_json)
        fixed_json = re.sub(r',\s*]', ']', fixed_json)
        
        # Fix 4: Handle True/False case (JSON requires lowercase)
        fixed_json = fixed_json.replace('True', 'true').replace('False', 'false')
        
        # Fix 5: Handle None (JSON requires null)
        fixed_json = fixed_json.replace('None', 'null')
        
        # Try to parse fixed JSON
        return json.loads(fixed_json)
        
    except json.JSONDecodeError as e2:
        print(f"Still failed to parse after fixing: {e2}")
        
        # Try to extract JSON object part
        try:
            # Find outermost curly brace content
            match = re.search(r'\{[^{}]*\}', json_str)
            if match:
                extracted_json = match.group()
                return json.loads(extracted_json)
        except:
            pass
        
        # Last attempt: if it's simple key-value pairs, build manually
        try:
            return parse_simple_keyvalue(json_str)
        except:
            print("All parsing attempts failed")
            return default
    
def evaluate(env_agent, env, topic, role_profiles, dialogue, eval_prompt):
    """Score current data
    """
    eval_prompt = Template(eval_prompt).substitute(
                                        topic=topic, env=env, 
                                        dialogue=dialogue, 
                                        role_profiles=role_profiles
                                        )
    eval_prompt = [{"role": "user", "content": eval_prompt}]
    response = env_agent.chat(eval_prompt)
    response = extract_and_parse_json(response)
    env_info = json.loads(response)

    return env_info


def extract_k_turns_dialog(json_data: Dict[str, Any], k: int, is_top: bool = True) -> List[str]:
    """
    Extract K consecutive turns of dialogue from JSON data, organize into unified list format
    
    Args:
        json_data: JSON object containing dialogue data
        k: Number of turns to extract
        is_top: True-extract K consecutive turns from beginning, False-extract K consecutive turns from random position
    
    Returns:
        Organized dialogue list, each element is formatted dialogue statement
    """
    try:
        # Get all turns
        turns = json_data.get("role_dialog", {}).get("turns", [])
        
        # If number of turns is less than K, take all
        if len(turns) <= k:
            start_index = 0
            actual_k = len(turns)
            print(f"Insufficient turns {len(turns)}, extracting all {len(turns)} turns")
        else:
            actual_k = k
            if is_top:
                # Extract K consecutive turns from beginning
                start_index = 0
                print(f"Extracting {actual_k} consecutive turns from beginning")
            else:
                # Extract K consecutive turns from random position
                max_start_index = len(turns) - k
                start_index = random.randint(0, max_start_index)
                print(f"Randomly extracting {actual_k} consecutive turns starting from turn {start_index + 1}")
        
        print(f"Total turns: {len(turns)}, Extracted turns: {actual_k}, Start position: Turn {start_index + 1}")
        
        # Store all dialogue statements
        all_dialogs = []
        
        # Extract consecutive K turns of dialogue
        for i in range(start_index, start_index + actual_k):
            if i >= len(turns):
                break
                
            turn_data = turns[i]
            turn_number = turn_data.get("turn", i + 1)
            dialog_history = turn_data.get("dialog_history", [])
            
            print(f"Turn {turn_number} contains {len(dialog_history)} dialogues")
            
            # Process each statement in each turn
            for dialog in dialog_history:
                # Ensure dialogue statement is string
                if isinstance(dialog, str) and dialog.strip():
                    # Directly keep original format (including name/narration prefix)
                    all_dialogs.append(dialog.strip())
                elif isinstance(dialog, dict):
                    # If dictionary format, try to extract content
                    content = dialog.get("content", "") or dialog.get("text", "")
                    role = dialog.get("role", "") or dialog.get("speaker", "")
                    if content and role:
                        formatted_dialog = f"{role} : {content}"
                        all_dialogs.append(formatted_dialog)
        
        print(f"Total extracted {len(all_dialogs)} dialogue statements")
        return all_dialogs
        
    except Exception as e:
        print(f"Error processing dialogue data: {e}")
        return []

def extract_k_turns_with_turn_info(json_data: Dict[str, Any], k: int, is_top: bool = True) -> Dict[str, Any]:
    """
    Enhanced version: Extract K consecutive turns of dialogue, preserving turn information
    
    Args:
        json_data: JSON object containing dialogue data
        k: Number of turns to extract
        is_top: True-extract K consecutive turns from beginning, False-extract K consecutive turns from random position
    
    Returns:
        Dictionary containing turn information and dialogue list
    """
    try:
        turns = json_data.get("role_dialog", {}).get("turns", [])
        
        # Determine start position
        if len(turns) <= k:
            start_index = 0
            actual_k = len(turns)
            method = "Extract all"
        else:
            actual_k = k
            if is_top:
                start_index = 0
                method = "Consecutive from beginning"
            else:
                max_start_index = len(turns) - k
                start_index = random.randint(0, max_start_index)
                method = "Random consecutive"
        
        result = {
            "total_turns": len(turns),
            "extracted_turns": actual_k,
            "start_turn": start_index + 1,
            "end_turn": start_index + actual_k,
            "method": method,
            "dialog_list": [],
            "turn_details": []
        }
        
        # Extract consecutive K turns of dialogue
        for i in range(start_index, start_index + actual_k):
            if i >= len(turns):
                break
                
            turn_data = turns[i]
            turn_number = turn_data.get("turn", i + 1)
            plot_flag = turn_data.get("plot", False)
            dialog_history = turn_data.get("dialog_history", [])
            
            turn_dialogs = []
            for dialog in dialog_history:
                if isinstance(dialog, str) and dialog.strip():
                    turn_dialogs.append(dialog.strip())
            
            result["dialog_list"].extend(turn_dialogs)
            result["turn_details"].append({
                "turn_number": turn_number,
                "plot": plot_flag,
                "dialog_count": len(turn_dialogs),
                "dialogs": turn_dialogs
            })
        
        print(f"Extraction completed: {method} extracted {actual_k} turns (Turn {start_index + 1}-{start_index + actual_k}) -> Got {len(result['dialog_list'])} dialogues")
        return result
        
    except Exception as e:
        print(f"Error processing dialogue data: {e}")
        return {"dialog_list": [], "turn_details": []}

# Usage example
def process_jsonl_file(file_path: str, k: int = 5, is_top: bool = True):
    """
    Process entire JSONL file, extract K consecutive turns for each JSON object
    
    Args:
        file_path: JSONL file path
        k: Number of turns to extract
        is_top: True-extract K consecutive turns from beginning, False-extract K consecutive turns from random position
    """
    results = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            for line_num, line in enumerate(file, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    json_data = json.loads(line)
                    dialog_id = json_data.get("dialog_id", f"unknown_{line_num}")
                    
                    print(f"\n=== Processing {dialog_id} ===")
                    
                    # Use basic version
                    dialogs = extract_k_turns_dialog(json_data, k, is_top)
                    
                    # Use enhanced version (optional)
                    enhanced_result = extract_k_turns_with_turn_info(json_data, k, is_top)
                    
                    results.append({
                        "env": json_data["plot"]["scene"],
                        "topic": json_data["plot"]["topic"],
                        "story_line": json_data["plot"]["story_line"],
                        "profiles": json_data["characters"]["profiles"],
                        "dialog_id": dialog_id,
                        "k": k,
                        "is_top": is_top,
                        "extracted_dialogs": dialogs,
                        "enhanced_info": enhanced_result
                    })
                    
                    # Print first few dialogues as examples
                    if dialogs:
                        print("First 3 dialogue examples:")
                        for i, dialog in enumerate(dialogs[:3]):
                            print(f"  {i+1}. {dialog}")
                    
                except json.JSONDecodeError as e:
                    print(f"Line {line_num} JSON parsing error: {e}")
                    continue
                except Exception as e:
                    print(f"Error processing line {line_num}: {e}")
                    continue
        
        print(f"\n=== Processing completed ===")
        print(f"Total processed {len(results)} dialogues")
        
        return results
        
    except FileNotFoundError:
        print(f"File does not exist: {file_path}")
        return []
    except Exception as e:
        print(f"Error processing file: {e}")
        return []

# Single JSON object processing example
def process_single_json(json_data: Dict[str, Any], k: int = 5, is_top: bool = True):
    """
    Process single JSON object
    
    Args:
        json_data: JSON data
        k: Number of turns to extract
        is_top: True-extract K consecutive turns from beginning, False-extract K consecutive turns from random position
    """
    method = "Consecutive from beginning" if is_top else "Random consecutive"
    print(f"=== Start processing single JSON ({method} extract {k} turns) ===")
    
    # Method 1: Simple extraction
    simple_dialogs = extract_k_turns_dialog(json_data, k, is_top)
    print(f"Simple version extracted {len(simple_dialogs)} dialogues")
    
    # Method 2: Detailed extraction
    detailed_result = extract_k_turns_with_turn_info(json_data, k, is_top)
    print(f"Detailed version extracted {len(detailed_result['dialog_list'])} dialogues")
    
    # Display results
    if simple_dialogs:
        print(f"\nExtracted dialogue list (Turn {detailed_result['start_turn']}-{detailed_result['end_turn']}):")
        for i, dialog in enumerate(simple_dialogs):
            print(f"{i+1}. {dialog}")
    
    return simple_dialogs, detailed_result

# Test function
def test_extraction_methods(json_data: Dict[str, Any], k: int = 3):
    """
    Test different extraction methods
    """
    print("=" * 50)
    print("Test consecutive extraction from beginning:")
    dialogs1, info1 = process_single_json(json_data, k, is_top=True)
    
    print("\n" + "=" * 50)
    print("Test random consecutive extraction:")
    dialogs2, info2 = process_single_json(json_data, k, is_top=False)
    
    print("\n" + "=" * 50)
    print("Test random consecutive extraction (again):")
    dialogs3, info3 = process_single_json(json_data, k, is_top=False)
    
    return {
        "top_method": info1,
        "random_method_1": info2,
        "random_method_2": info3
    }

# Save results to file
def save_results(results, output_file):
    """Save processing results to JSON file"""
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"Results saved to: {output_file}")



def get_subfolder_names(folder_path):
    """
    Get all subfolder names under folder
    
    Args:
        folder_path: Target folder path
    
    Returns:
        Subfolder name list
    """
    try:
        # Check if folder exists
        if not os.path.exists(folder_path):
            print(f"Folder does not exist: {folder_path}")
            return []
        
        if not os.path.isdir(folder_path):
            print(f"Path is not a folder: {folder_path}")
            return []
        
        # Get all items
        all_items = os.listdir(folder_path)
        
        # Filter subfolders
        subfolders = []
        for item in all_items:
            item_path = os.path.join(folder_path, item)
            if os.path.isdir(item_path):
                subfolders.append(item)
        
        # Sort by name
        subfolders.sort()
        
        print(f"Found {len(subfolders)} subfolders in '{folder_path}'")
        return subfolders
        
    except PermissionError:
        print(f"No permission to access folder: {folder_path}")
        return []
    except Exception as e:
        print(f"Error getting subfolders: {e}")
        return []
    
import glob
import os

def get_jsonl_files_glob(folder_path):
    """
    Use glob to get all jsonl file paths
    
    Args:
        folder_path: Target folder path
    
    Returns:
        jsonl file full path list
    """
    try:
        # Match all .jsonl files
        pattern = os.path.join(folder_path, "*.jsonl")
        jsonl_files = glob.glob(pattern)
        
        # Sort to ensure consistent order
        jsonl_files.sort()
        
        print(f"Found {len(jsonl_files)} jsonl files in '{folder_path}'")
        return jsonl_files
        
    except Exception as e:
        print(f"Error getting jsonl files: {e}")
        return []    



def calculate_average_score(data: dict) -> float:
    """
    Recursively scan JSON, collect all 'score' fields and calculate average score
    :param data: dict format JSON
    :return: Average score (float, keep 2 decimal places)
    """
    scores = []

    def extract_scores(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k == "score" and isinstance(v, (int, float)):
                    scores.append(v)
                else:
                    extract_scores(v)
        elif isinstance(obj, list):
            for item in obj:
                extract_scores(item)

    extract_scores(data)

    if not scores:
        return 0.0
    
    return round(sum(scores) / len(scores), 3)

def write_list_to_json_basic(data_list, file_path):
    """
    Basic version: Write list to JSON file
    
    Args:
        data_list: List to write
        file_path: Output file path
    """
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data_list, f, ensure_ascii=False, indent=2)
        
        print(f"List successfully written: {file_path}")
        print(f"Data written: {len(data_list)} items")
        
    except Exception as e:
        print(f"Error writing file: {e}")

# Concise version, directly return required format
def get_formatted_metrics(data_dict, denominator):
    """
    Concise version, directly return formatted results
    """
    divided_values = {key: round(value / denominator, 3) for key, value in data_dict.items()}
    values = list(divided_values.values())
    std_deviation = round((sum((x - sum(values)/len(values)) ** 2 for x in values) / len(values)) ** 0.5, 3)
    
    # Directly return formatted string
    formatted_results = {}
    for key, value in divided_values.items():
        formatted_results[key] = f"{value} ± {std_deviation}"
    
    return formatted_results

def get_formatted_metrics_fix(data_dict, denominator):
    """
    Correct version: Each key calculates its own mean and standard deviation
    """
    formatted_results = {}
    
    for key, values in data_dict.items():
        # Normalize multiple measurements for each key
        normalized_values = [round(value / denominator, 3) for value in values]
        
        # Calculate mean
        mean_value = round(sum(normalized_values) / len(normalized_values), 3)
        
        # Calculate standard deviation
        variance = sum((x - mean_value) ** 2 for x in normalized_values) / len(normalized_values)
        std_deviation = round(variance ** 0.5, 3)
        
        # Format results
        formatted_results[key] = f"{mean_value} ± {std_deviation}"
    
    return formatted_results
# Usage example

import json

def load_model_data(json_file_path):
    """
    Load model data from JSON file
    
    Args:
        json_file_path (str): JSON file path
        
    Returns:
        tuple: (Model name list, entire JSON content list)
    """
    try:
        # Read JSON file
        with open(json_file_path, 'r', encoding='utf-8') as file:
            json_data = json.load(file)
        
        # Extract all model names
        model_names = []
        for item in json_data:
            # Each item is a dictionary, key is the model name
            model_name = list(item.keys())[0]  # Get first key (also the only key)
            model_names.append(model_name)
        
        return model_names, json_data
    
    except FileNotFoundError:
        print(f"Error: File {json_file_path} not found")
        return [], []
    except json.JSONDecodeError:
        print(f"Error: File {json_file_path} is not valid JSON format")
        return [], []
    except Exception as e:
        print(f"Error reading file: {e}")
        return [], []
    
    
if __name__ == "__main__":
    # Assume your JSON data is already loaded as variable data
    
    """
    First determine whether it's Chinese or English
    """
    all_result = []
    
    eval_lang_type = "en"
    json_file = f"result_{eval_lang_type}.json"
    model_names_already, full_data = load_model_data(json_file)
    all_result = full_data
    
    """Next get different files based on different models
    """
    if eval_lang_type == "en":
            data_path = "/data/sampled_dialogues_en"
    else:
        data_path = "/data/sampled_dialogues_zh"
    model_names = get_subfolder_names(data_path)
    new_model_names = [item for item in model_names if item not in model_names_already]
    if len(new_model_names) == 0:
        pass
    # ipdb.set_trace()
    """Next traverse each model folder, each model folder has several dialogues, then evaluate these dialogue data
    """
    eval_agent = LLM_generate(model_in='gpt-4o')
    critic_dims = ["DF", "CF", "EE", "SQ", "PP"]
    for model in model_names:
        if eval_lang_type == "en":
            data_path = "/data/sampled_dialogues_en"
        else:
            data_path = "/data/sampled_dialogues_zh"
        single_model_dict = {}
        data_path = f"{data_path}/{model}"
        # Next get all jsonl files in this folder
        jsonl_files = get_jsonl_files_glob(data_path)
        model_score = {}
        model_score_real = {}
        for item in critic_dims:
            model_score[item] = []  # Score initialization
            model_score_real[item] = 0  # Score initialization
            
        """Next score each jsonl
        """
        this_model_index = len(jsonl_files)
        for single_jsonl in jsonl_files:
            try:
                # First extract the multi-turn dialogue we want to construct for evaluation
                results_4_SQ = process_jsonl_file(single_jsonl, k=10, is_top=True)
                results_4_SQ = results_4_SQ[0]
                results = process_jsonl_file(single_jsonl, k=10, is_top=False)
                results = results[0]
                
                env = results["env"]
                topic = results["topic"]
                story_line = results["topic"]
                pure_turns = results["extracted_dialogs"]
                profiles = results["profiles"]
                critic_dims = ["DF", "CF", "EE", "SQ", "PP"]
                
                # Temporarily store all dimension scores for this round
                temp_scores = {}
                
                """Next, give specific scores for each evaluation dimension"""
                for critic_dim in critic_dims:
                    # Evaluate special data
                    if critic_dim == "SQ":
                        env_temp = results_4_SQ["env"]
                        topic_temp = results_4_SQ["topic"]
                        story_line_temp = results_4_SQ["topic"]
                        pure_turns_temp = results_4_SQ["extracted_dialogs"]
                        profiles_temp = results_4_SQ["profiles"]
                    else:
                        env_temp = env
                        topic_temp = topic
                        story_line_temp = story_line
                        pure_turns_temp = pure_turns
                        profiles_temp = profiles
                        
                    eval_result = evaluate(eval_agent, env_temp, topic_temp, profiles_temp, pure_turns_temp, eval_prompt[critic_dim])
                    score = calculate_average_score(eval_result)
                    temp_scores[critic_dim] = score
                
                # Only update final results when all dimensions are successfully calculated
                for critic_dim in critic_dims:
                    model_score[critic_dim].append(temp_scores[critic_dim])
                    model_score_real[critic_dim] += temp_scores[critic_dim]
                    
            except Exception as e:
                this_model_index -= 1
                print(f"Error processing file {single_jsonl}: {str(e)}")
                continue
        if this_model_index == 0:
            single_model_dict[model] = [0, 0]
        else:
            result3 = get_formatted_metrics_fix(model_score, this_model_index)
            result_real = get_formatted_metrics(model_score_real, this_model_index)
            single_model_dict[model] = [result3, result_real]
        all_result.append(single_model_dict)
        # ipdb.set_trace()
    write_list_to_json_basic(all_result, f"result_{eval_lang_type}.json")