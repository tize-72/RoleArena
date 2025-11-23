import ipdb
import argparse
from eval_prompt_new import eval_prompt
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
sys.path.append("path_to_role_arena")
from config.mapping import model_config

# Used to generate profiles
class LLM_generate(object):
    
    def __init__(self, model_in=None, config=None):
        self.model_in = model_in
        self.base_url = model_config["openai"][self.model_in]["base_url"]
        self.api_key = model_config["openai"][self.model_in]["headers"]["api_key"]
        self.client = openai.Client(base_url=self.base_url, api_key=self.api_key)

    def chat(self, content, json_schema=None):
        self.history = content
        response = self.client.chat.completions.create(
            model=self.model_in,
            messages=self.history,
            temperature=0.6,
            max_tokens=8096,
            response_format={
            "type": "json_schema",
            "json_schema": {"name": "foo", "schema": json.loads(json_schema)},
            } if json_schema else None,
        )
        answer = response.choices[0].message.content
        print(answer)

        return answer


def extract_and_parse_json(response):
    """Extract and parse JSON from response with prefix text"""
    
    # Method 1: Use regex to extract JSON part
    json_match = re.search(r'\{.*\}', response, re.DOTALL)
    if json_match:
        json_str = json_match.group(0)
        try:
            return json_str
        except json.JSONDecodeError as e:
            print("JSON parse error:", e)
            print("Extracted JSON string:", repr(json_str))
            return {}
    else:
        print("No JSON content found")
        print("Raw response:", response)
        return {}
    
def parse_simple_keyvalue(text):
    """Parse simple key-value format"""
    result = {}
    
    # Match "key": value pattern
    pattern = r'"([^"]+)"\s*:\s*("[^"]*"|true|false|null|\d+\.?\d*)'
    matches = re.findall(pattern, text)
    
    for key, value in matches:
        # Handle string values
        if value.startswith('"') and value.endswith('"'):
            result[key] = value[1:-1]
        # Handle booleans and null
        elif value == 'true':
            result[key] = True
        elif value == 'false':
            result[key] = False
        elif value == 'null':
            result[key] = None
        # Handle numbers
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
        default: Default value if parsing fails
    
    Returns:
        Parsed JSON object or default
    """
    if not json_str or not isinstance(json_str, str):
        return default
    
    # Try direct parse first
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        print(f"JSON parse error: {e}")
        print(f"Error position: Line {e.lineno} column {e.colno}")
        print(f"Error snippet: ...{json_str[max(0, e.pos-50):e.pos+50]}...")
    
    # Attempt to fix common errors
    try:
        # Fix 1: Handle missing commas
        fixed_json = re.sub(r'("[^"]*")\s*("[^"]*")', r'\1,\2', json_str)
        
        # Fix 2: Handle single quotes (JSON should use double quotes)
        fixed_json = fixed_json.replace("'", '"')
        
        # Fix 3: Handle trailing commas
        fixed_json = re.sub(r',\s*}', '}', fixed_json)
        fixed_json = re.sub(r',\s*]', ']', fixed_json)
        
        # Fix 4: Handle True/False case (JSON needs lowercase)
        fixed_json = fixed_json.replace('True', 'true').replace('False', 'false')
        
        # Fix 5: Handle None (JSON needs null)
        fixed_json = fixed_json.replace('None', 'null')
        
        # Try parsing fixed JSON
        return json.loads(fixed_json)
        
    except json.JSONDecodeError as e2:
        print(f"Still failed after fixes: {e2}")
        
        # Try extracting JSON object part
        try:
            # Find outermost braces content
            match = re.search(r'\{[^{}]*\}', json_str)
            if match:
                extracted_json = match.group()
                return json.loads(extracted_json)
        except:
            pass
        
        # Last try: If simple key-value, build manually
        try:
            return parse_simple_keyvalue(json_str)
        except:
            print("All parse attempts failed")
            return default
    
def evaluate(eval_agent, env, topic, role_profiles, dialogue, eval_prompt):
    """Get score for current data"""
    eval_prompt = Template(eval_prompt).substitute(
                                        topic=topic, env=env, 
                                        dialogue=dialogue, 
                                        role_profiles=role_profiles
                                        )
    eval_prompt = [{"role": "user", "content": eval_prompt}]
    response = eval_agent.chat(eval_prompt)
    response = extract_and_parse_json(response)
    try:
        env_info = json.loads(response)
    except json.JSONDecodeError as e:
        print(f"JSON broken: {e} | Raw: {response[:200]}...")  # Debug
        # Manual fix: Assume broken at comma, add with regex
        import re
        fixed = re.sub(r'(".*?")(\s*"[^"]*":)', r'\1,\2', response)  # "value" "key" → "value", "key"
        env_info = json.loads(fixed)

    return env_info


def extract_k_turns_dialog(json_data: Dict[str, Any], k: int, is_top: bool = True) -> List[str]:
    """
    Extract K consecutive turns of dialogue from JSON data, format into unified list
    
    Args:
        json_data: JSON object containing dialogue data
        k: Number of turns to extract
        is_top: True - take K turns from start, False - random consecutive K turns
    
    Returns:
        Formatted dialogue list, each element is a dialogue statement
    """
    try:
        # Get all turns
        turns = json_data.get("role_dialog", {}).get("turns", [])
        
        # If turns <= k, take all
        if len(turns) <= k:
            start_index = 0
            actual_k = len(turns)
            print(f"Turns insufficient {len(turns)}, extract all {len(turns)} turns")
        else:
            actual_k = k
            if is_top:
                # Take K turns from start
                start_index = 0
                print(f"Extract consecutive {actual_k} turns from start")
            else:
                # Random position for consecutive K turns
                max_start_index = len(turns) - k
                start_index = random.randint(0, max_start_index)
                print(f"Random consecutive extract {actual_k} turns starting from turn {start_index + 1}")
        
        print(f"Total turns: {len(turns)}, Extracted turns: {actual_k}, Start position: Turn {start_index + 1}")
        
        # Store all dialogue statements
        all_dialogs = []
        
        # Extract consecutive K turns
        for i in range(start_index, start_index + actual_k):
            if i >= len(turns):
                break
                
            turn_data = turns[i]
            turn_number = turn_data.get("turn", i + 1)
            dialog_history = turn_data.get("dialog_history", [])
            
            print(f"Turn {turn_number} contains {len(dialog_history)} dialogues")
            
            # Process each statement in turn
            for dialog in dialog_history:
                # Ensure dialogue is string
                if isinstance(dialog, str) and dialog.strip():
                    # Keep original format (with name/narration prefix)
                    all_dialogs.append(dialog.strip())
                elif isinstance(dialog, dict):
                    # If dict, extract content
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
    Enhanced version: Extract K consecutive turns and retain turn info
    
    Args:
        json_data: JSON object containing dialogue data
        k: Number of turns to extract
        is_top: True - take K turns from start, False - random consecutive K turns
    
    Returns:
        Dict with turn info and dialogue list
    """
    try:
        turns = json_data.get("role_dialog", {}).get("turns", [])
        
        # Determine start position
        if len(turns) <= k:
            start_index = 0
            actual_k = len(turns)
            method = "all extracted"
        else:
            actual_k = k
            if is_top:
                start_index = 0
                method = "start consecutive"
            else:
                max_start_index = len(turns) - k
                start_index = random.randint(0, max_start_index)
                method = "random consecutive"
        
        result = {
            "total_turns": len(turns),
            "extracted_turns": actual_k,
            "start_turn": start_index + 1,
            "end_turn": start_index + actual_k,
            "method": method,
            "dialog_list": [],
            "turn_details": []
        }
        
        # Extract consecutive K turns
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
        
        print(f"Extraction complete: {method} extract {actual_k} turns (turns {start_index + 1}-{start_index + actual_k}) -> got {len(result['dialog_list'])} dialogues")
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
        is_top: True - take K turns from start, False - random consecutive K turns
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
                        "env" : json_data["plot"]["scene"],
                        "topic" : json_data["plot"]["topic"],
                        "story_line" : json_data["plot"]["story_line"],
                        "profiles" : json_data["characters"]["profiles"],
                        "dialog_id": dialog_id,
                        "k": k,
                        "is_top": is_top,
                        "extracted_dialogs": dialogs,
                        "enhanced_info": enhanced_result
                    })
                    
                    # Print first few dialogues as example
                    if dialogs:
                        print("First 3 dialogue examples:")
                        for i, dialog in enumerate(dialogs[:3]):
                            print(f"  {i+1}. {dialog}")
                    
                except json.JSONDecodeError as e:
                    print(f"Line {line_num} JSON parse error: {e}")
                    continue
                except Exception as e:
                    print(f"Error processing line {line_num}: {e}")
                    continue
        
        print(f"\n=== Processing complete ===")
        print(f"Total processed {len(results)} dialogues")
        
        return results
        
    except FileNotFoundError:
        print(f"File not found: {file_path}")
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
        k: Turns to extract
        is_top: True - take K turns from start, False - random consecutive K turns
    """
    method = "start consecutive" if is_top else "random consecutive"
    print(f"=== Start processing single JSON ({method} extract {k} turns) ===")
    
    # Method 1: Simple extraction
    simple_dialogs = extract_k_turns_dialog(json_data, k, is_top)
    print(f"Simple version extracted {len(simple_dialogs)} dialogues")
    
    # Method 2: Detailed extraction
    detailed_result = extract_k_turns_with_turn_info(json_data, k, is_top)
    print(f"Detailed version extracted {len(detailed_result['dialog_list'])} dialogues")
    
    # Display results
    if simple_dialogs:
        print(f"\nExtracted dialogue list (turns {detailed_result['start_turn']}-{detailed_result['end_turn']}):")
        for i, dialog in enumerate(simple_dialogs):
            print(f"{i+1}. {dialog}")
    
    return simple_dialogs, detailed_result

# Test function
def test_extraction_methods(json_data: Dict[str, Any], k: int = 3):
    """
    Test different extraction methods
    """
    print("=" * 50)
    print("Test start consecutive extraction:")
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
    Get all subfolder names in a folder
    
    Args:
        folder_path: Target folder path
    
    Returns:
        List of subfolder names
    """
    try:
        # Check if folder exists
        if not os.path.exists(folder_path):
            print(f"Folder not found: {folder_path}")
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
        List of full jsonl file paths
    """
    try:
        # Match all .jsonl files
        pattern = os.path.join(folder_path, "*.jsonl")
        jsonl_files = glob.glob(pattern)
        
        # Sort for consistent order
        jsonl_files.sort()
        
        print(f"Found {len(jsonl_files)} jsonl files in '{folder_path}'")
        return jsonl_files
        
    except Exception as e:
        print(f"Error getting jsonl files: {e}")
        return []    



def calculate_average_score(data: dict) -> float:
    """
    Recursively scan JSON, collect all 'score' fields and calculate average
    :param data: dict format JSON
    :return: Average score (float, 3 decimal places)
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
        
        print(f"List written successfully: {file_path}")
        print(f"Written data count: {len(data_list)} items")
        
    except Exception as e:
        print(f"Error writing file: {e}")

# Concise version, directly return formatted results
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
    Correct version: Calculate mean and std for each key separately
    """
    formatted_results = {}
    
    for key, values in data_dict.items():
        # Normalize multiple measurements for each key
        normalized_values = [round(value / denominator, 3) for value in values]
        
        # Calculate mean
        mean_value = round(sum(normalized_values) / len(normalized_values), 3)
        
        # Calculate std
        variance = sum((x - mean_value) ** 2 for x in normalized_values) / len(normalized_values)
        std_deviation = round(variance ** 0.5, 3)
        
        # Format result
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
        tuple: (list of model names, full JSON content list)
    """
    try:
        # Read JSON file
        with open(json_file_path, 'r', encoding='utf-8') as file:
            json_data = json.load(file)
        
        # Extract all model names
        model_names = []
        for item in json_data:
            # Each item is a dict, key is model name
            model_name = list(item.keys())[0]  # Get first key (only key)
            model_names.append(model_name)
        
        return model_names, json_data
    
    except FileNotFoundError:
        print(f"Error: File {json_file_path} not found")
        return [], []
    except json.JSONDecodeError:
        print(f"Error: File {json_file_path} is not valid JSON")
        return [], []
    except Exception as e:
        print(f"Error reading file: {e}")
        return [], []
    
    
if __name__ == "__main__":
    """
    Determine if it's Chinese or English
    """
    all_result = []
    
    eval_lang_type = "zh"
    json_file = f"path_to_result_{eval_lang_type}.json"
    model_names_already, full_data = load_model_data(json_file)
    all_result = full_data
    
    """Next, get different files for different models"""
    if eval_lang_type == "en":
            data_path = "path_to_simu_data/en"
    else:
        data_path = "path_to_simu_data/zh"
    model_names = get_subfolder_names(data_path)
    new_model_names = [item for item in model_names if item not in model_names_already]
    if len(new_model_names) == 0:
        pass
    # ipdb.set_trace()
    """Next, traverse each model folder, each has several dialogues, evaluate these dialogue data"""
    # Define multiple judge models
    judge_models = ['claude-sonnet-4-5-20250929', 'GPT-4o']  # Adjust as needed
    eval_agents = {judge: LLM_generate(model_in=judge) for judge in judge_models}
    
    # Prepare independent all_result for each judge
    judge_results = {judge: full_data.copy() for judge in judge_models}
    
    # Overall results: average score per model
    overall_model_scores = {}
    
    critic_dims = ["DF", "CF", "EE", "SQ", "PP"]
    for model in model_names:
        if eval_lang_type == "en":
            data_path = "path_to_simu_data/en"
        else:
            data_path = "path_to_simu_data/zh"
        single_model_dict_per_judge = {judge: {} for judge in judge_models}
        data_path = f"{data_path}/{model}"
        # Next, get all jsonl in this folder
        jsonl_files = get_jsonl_files_glob(data_path)
        
        # Initialize scores for each judge and overall
        judge_model_scores = {judge: {dim: [] for dim in critic_dims} for judge in judge_models}
        overall_model_score = {dim: [] for dim in critic_dims}
        
        """Next, score each jsonl"""
        this_model_index = len(jsonl_files)
        for single_jsonl in jsonl_files:
            try:
                # First, extract multi-turn dialogue for evaluation
                results_4_SQ  = process_jsonl_file(single_jsonl, k=10, is_top=True)
                results_4_SQ = results_4_SQ[0]
                results = process_jsonl_file(single_jsonl, k=10, is_top=False)
                results = results[0]
                env = results["env"]
                topic = results["topic"]
                story_line = results["topic"]
                pure_turns = results["extracted_dialogs"]
                profiles = results["profiles"]
                
                """Next, give specific scores for each evaluation dimension"""

                # Calculate scores for each judge
                for judge in judge_models:
                    eval_agent = eval_agents[judge]
                    temp_scores = {}
                    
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
                    
                    # Update scores for each judge
                    for critic_dim in critic_dims:
                        judge_model_scores[judge][critic_dim].append(temp_scores[critic_dim])
                        overall_model_score[critic_dim].append(temp_scores[critic_dim])
                
            except Exception as e:
                this_model_index -= 1
                print(f"Error processing file {single_jsonl}: {str(e)}")
                continue
        
        if this_model_index == 0:
            for judge in judge_models:
                single_model_dict_per_judge[judge][model] = [0, 0]
            overall_model_scores[model] = [0, 0]
        else:
            # Generate results for each judge
            for judge in judge_models:
                result3 = get_formatted_metrics_fix(judge_model_scores[judge], this_model_index)
                result_real = get_formatted_metrics_fix({dim: [sum(judge_model_scores[judge][dim])] * this_model_index for dim in critic_dims}, this_model_index)
                single_model_dict_per_judge[judge][model] = [result3, result_real]
            
            # Overall average results
            overall_result3 = get_formatted_metrics_fix(overall_model_score, this_model_index * len(judge_models))
            overall_result_real = get_formatted_metrics_fix({dim: [sum(overall_model_score[dim])] * (this_model_index * len(judge_models)) for dim in critic_dims}, this_model_index * len(judge_models))
            overall_model_scores[model] = [overall_result3, overall_result_real]
        
        # Update all_result for each judge
        for judge in judge_models:
            judge_results[judge].append(single_model_dict_per_judge[judge])
    
    # Save separate results for each judge
    for judge in judge_models:
        write_list_to_json_basic(judge_results[judge], f"result_{eval_lang_type}_{judge}.json")
    
    # Save overall results
    overall_result = []
    for model in model_names:
        overall_result.append({model: overall_model_scores[model]})
    write_list_to_json_basic(overall_result, f"overall_result_{eval_lang_type}.json")
