import time
import openai
import ipdb
import json
import random
from utils.utils import *
from utils.schema_list import *
from string import Template
from other.prompt_use_en import PromptAll
import re
import argparse
import yaml
from pathlib import Path
from config.mapping import model_config
import ast
import concurrent.futures
import traceback
import sys
import math


def get_min_max(require_turns, min_d=3, max_d=5):
    ceil_div_3 = math.ceil(require_turns / min_d)
    ceil_div_6 = math.ceil(require_turns / max_d)
    return ceil_div_6, ceil_div_3


# Used to generate profile
class LLM_generate(object):
    
    def __init__(self, name, profile, config=None):
        self.history = []
        self.name = name
        self.profile = profile
        self.base_url = model_config["openai"][config["model"]]["base_url"]
        self.api_key = model_config["openai"][config["model"]]["headers"]["api_key"]
        # self.base_url = config["agent_api_base"] if config and "agent_api_base" in config else "http://"
        self.client = openai.Client(base_url=self.base_url, api_key=self.api_key)
        self.memory = []
        self.summary = ""
        self.model = config["model"] if config and "model" in config else "qwen2.5:72b"
        self.config = config
    
    def update(self, content):
        self.history += content
    
    def update_role_memory1(self, prompt_all):
        """
        Update history summary, update historical dialogue to a relatively brief summary
        """
        messages = []
        system_message = [item for item in self.history if "system" in item["role"]]
        for item in self.history:
            if "system" not in item["role"]:
                messages.append(item)
        prompt = prompt_all.zh_prompt["summary_prompt"]
        prompt = Template(prompt).substitute(dialogue=messages)
        prompt = [{"role": "user", "content": prompt}]
        summary_generate = self.chat(prompt)
        self.delete_last()
        self.memory += [{"role": "system", "content": "Summary of conversation history:\n" + summary_generate}]
        self.history = system_message + self.memory + self.history[-2:]


    def update_role_memory(self, prompt_all):
        """
        Update history summary, update historical dialogue to a relatively brief summary
        """
        messages = []
        system_message = [item for item in self.history if "system" in item["role"]]
        for item in self.history:
            if "system" not in item["role"]:
                messages.append(item)
        self.history = system_message + self.history[-4:]
        
    def update_summary(self, prompt_all):
        """
        Update history summary, update historical dialogue to a relatively brief summary
        """
        history = self.history[1:-2]
        prompt = prompt_all.zh_prompt["summary_prompt"]
        prompt = Template(prompt).substitute(dialogue=history)
        prompt = [{"role": "user", "content": prompt}]
        summary_generate = self.chat(prompt)
        self.delete_last()
        summary_generate = [{"role": "user", "content": "Summary of conversation history: \n" + summary_generate}]
        self.history = [self.history[0]] + summary_generate + self.history[-2:]
    
    def delete_last(self):
        # Delete the last history record
        self.history = self.history[:-1]
    
    def chat(self, content, json_schema=None):
        # messages = self.history + [{"role": "user", "content": content}]
        self.history = self.history + content
        response = self.client.chat.completions.create(
            model=self.config['model'],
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

class DataColector:

    def __init__(self):
        self.meta_data = {
            "dialogue_id": "", # Dialogue ID
            "plot": {
                "scene": "", # Story starting scene
                "topic": "", # Story theme
                "story_line": "", # Story plot line
            },
            "characters": {
                "profiles": [], # Character list
            },
            "role_dialogue": {
                "turns": [], # Multi-turn dialogue between characters, including environment
                "pure_turns": [], # Multi-turn dialogue between characters, pure character dialogue
                "narrations": [] # Narration for each turn
            },
            "all_conversation": [], # All conversations including environment and critics
            "plot_summary_turn": 0, # Which turn to start summarizing the story
        }
    
    def get_meta_data(self):
        return self.meta_data

def extract_plot_nodes(plot_text):
    """
    More advanced version, handling more complex situations
    """
    # Preprocessing: remove line breaks, merge spaces
    text = re.sub(r'\s+', ' ', plot_text.replace('\n', ' ').replace('\r', ' ')).strip()
    
    # Method 1: Use regular expression matching
    pattern1 = r'(\d+\.\s*[^\.]*(?:\.[^\d]*)*)(?=\s*\d+\.|$)'
    nodes1 = re.findall(pattern1, text)
    
    # Method 2: Split by numbers
    pattern2 = r'(\d+\.)'
    parts = re.split(pattern2, text)
    
    nodes2 = []
    for i in range(1, len(parts), 2):
        if i + 1 < len(parts):
            node = parts[i] + parts[i + 1]
            nodes2.append(node.strip())
    
    # Choose the method with more results
    if len(nodes1) >= len(nodes2):
        result = nodes1
    else:
        result = nodes2
    
    # Clean results
    cleaned_result = []
    for node in result:
        node = node.strip()
        # Remove possible extra periods at the end (keep one)
        node = re.sub(r'\.+$', '.', node)
        # Ensure it ends with a period (if not ending with punctuation)
        if not re.search(r'[\.!?]$', node):
            node += '.'
        cleaned_result.append(node)
    
    return cleaned_result



def write_jsonl_advanced(data: Union[Dict[Any, Any], List[Dict[Any, Any]]], 
                        file_path: str, 
                        overwrite_if_exists: bool = False) -> None:
    """
    Enhanced JSONL writing function, supports single or batch writing
    
    Parameters:
        data: JSON data to write, can be single dictionary or dictionary list
        file_path: JSONL file path
        overwrite_if_exists: If file exists, whether to clear before writing
    """
    # Determine file writing mode
    if overwrite_if_exists and os.path.exists(file_path):
        write_mode = 'w'
    else:
        write_mode = 'a'
    
    # Ensure data is in list form
    if isinstance(data, dict):
        data = [data]
    
    # Write data to file
    with open(file_path, write_mode, encoding='utf-8') as f:
        for item in data:
            json.dump(item, f, ensure_ascii=False)
            f.write('\n')



def get_roles(config):
    """Get all roles for current dialogue
    1. Support getting two-person role groups, or multi-person role groups
    """
    # Read role setting file
    with open('xxx.json', 'r', encoding='utf-8') as f:
        persona_list = json.load(f)
    idx_list = list(range(0, len(persona_list)))
    pairs_num = config["role_pairs"]  # Randomly select several pairs of roles for dialogue
    select_pairs = get_random_pairs(idx_list, pairs_num) # Randomly select several pairs

    return persona_list, select_pairs


def set_random_seed(seed):
    random.seed(seed)


def read_yaml(file_path):

    """
    Enhanced function to read YAML file
    
    Args:
        file_path (str): YAML file path
        default_data: Default data if file doesn't exist
        create_if_missing (bool): Whether to create if file doesn't exist
        
    Returns:
        dict/list: Parsed data
    """
    file_path = './config/' + file_path
    file_path = Path(file_path)
    
    # Read file
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            return yaml.safe_load(file)
    except yaml.YAMLError as e:
        raise ValueError(f"YAML parsing error: {e}")
    except Exception as e:
        raise Exception(f"File reading failed: {e}")



def env_construct_story(role_profile_list, prompt_all, config=None):
    """Generate environment and story for these roles
    """
    prompt = prompt_all.zh_prompt["env_agent_story_v9"]
    min_d, max_d = get_min_max(config["require_turns"])
    env_agent = LLM_generate("env", profile='', config=config) # Environment agent
    env_agent.history = env_agent.history + [{"role": "system", "content": "You are an environmental simulator responsible for role-playing games."},
                                             {"role": "user", "content": "Character information in the current scene: {} \n".format(role_profile_list)}]
    story_generate_prompt = Template(prompt).substitute(role_nums=len(role_profile_list),
                                                                role_profiles=role_profile_list,
                                                                require_turns=config["require_turns"],
                                                                min_d=min_d,
                                                                max_d=max_d)
    story_generate_prompt = [{"role": "user", "content": story_generate_prompt}]
    
    story_original = env_agent.chat(story_generate_prompt, story_generate_schema)
    story = json.loads(story_original) # Story format organization
    env_agent.delete_last() # Delete the last user input
    # ipdb.set_trace()
    return story_original, story, env_agent


def character_agent_init(persona_list, prompt_all, config=None):
    """Initialize all agents
    """
    agent_set = [LLM_generate(persona_list[i]["Name"], persona_list[i], config=config) for i in range(len(persona_list))] # Register role list
    # Register environment and role information into different agents, simultaneously initialize memory for different agents
    prompt = prompt_all.zh_prompt["agent_init"]
    # Register current scene role information and environment into environment agent
    for agent in agent_set:
        # First register environment and role information
        other_role_info_list = [o_agent.profile for o_agent in agent_set if o_agent != agent]
        role_info = Template(prompt).substitute(role_profile=agent.profile,
                                                    other_role_info=other_role_info_list,
                                                    )
        agent.history.append({"role": "system", "content": role_info})

    return agent_set




def remove_role_comprehension(role_list, role_name):
    """
    Use list comprehension to remove specified role name from role list
    
    Parameters:
        role_list: Role name list
        role_name: Role name to remove
    
    Returns:
        Updated role list
    """
    return [role for role in role_list if role != role_name]


def agent_dialogue_func(agent, dialogue_history, prompt_all, config=None):
    """Character dialogue
    """
    dialogue_prompt = Template(prompt_all.zh_prompt["agent_dialogue_v6"]).substitute(target_user=dialogue_history[-1]["role"] if len(dialogue_history)>0 else "None",
                                                                                  name=agent.name,
                                                                                  narration=dialogue_history[0]["content"] if len(dialogue_history[0]["content"])>0 else "None",
    )
    dialogue_prompt = [{"role": "user", "content": dialogue_prompt}]
    response = agent.chat(dialogue_prompt, None)
    agent.delete_last() # Delete the last user input

    return response

def env_agent_first_process(env_agent, story, prompt_all, unspeaking_character, config=None):
    """Environment agent advances the story
    """
    dialogue_process_content = Template(prompt_all.zh_prompt["env_first_process"]).substitute(unspeaking_character=unspeaking_character,
                                                                                story_line=story["plot_lines"],
                                                                                env=story["env"]
                                                                                )
    dialogue_prompt = [{"role": "user", "content": dialogue_process_content}]
    response = env_agent.chat(dialogue_prompt, env_first_process_schema)
    response = extract_and_parse_json(response)
    env_agent.delete_last() # Delete the last user input
    env_info = json.loads(response)

    return env_info


def get_recent_dialogue(all_conversation, now_dialogue, pure=False):
    """Get recent dialogue content
    """
    now_dialogue = now_dialogue
    index = -1
    index_range = [1, 2, 3, 5]
    for item in index_range:
        if all_conversation and len(all_conversation.meta_data["role_dialogue"]["turns"])>= item:
            index = item
    pure=False
    # ipdb.set_trace()
    if index > 0:
        now_dialogue = all_conversation.meta_data["role_dialogue"]["turns"][0-index:] + now_dialogue
        
    return now_dialogue
                                   

def get_recent_Narration(all_conversation, now_dialogue, pure=False):
    """Get recent dialogue narration
    """
    now_dialogue = now_dialogue
    index = -1
    index_range = [1, 2, 5, 8]
    for item in index_range:
        if all_conversation and len(all_conversation.meta_data["narrations"]["narration_history"])>= item:
            index = item
    pure=False
    # ipdb.set_trace()
    if index > 0:
        now_dialogue = all_conversation.meta_data["narrations"]["narration_history"][0-index:] + now_dialogue
        
    return now_dialogue
    

def judge_plot(env_agent, now_dialogue, all_conversation, prompt_all, now_plot_turns, nodes_list=None, config=None):
    """Determine whether plot advancement is needed under current dialogue
    """
    pre_nodes, now_nodes, next_nodes = nodes_list if nodes_list else ("None", "None", "None")
    now_dialogue = get_recent_dialogue(all_conversation, now_dialogue)
    min_d, max_d = get_min_max(config["require_turns"])
    judge = Template(prompt_all.zh_prompt["judge_v4"]).substitute(now_dialogue=now_dialogue,
                                                                                        pre_plot=pre_nodes,
                                                                                        now_plot=now_nodes,
                                                                                        next_plot=next_nodes,
                                                                                        now_plot_turns=now_plot_turns,
                                                                                        min_d=min_d,
                                                                                        max_d=max_d
                                                                                        )
    judge_prompt = [{"role": "user", "content": judge}]
    response = env_agent.chat(judge_prompt, judge_schema)
    response = extract_and_parse_json(response)
    env_agent.delete_last() # Delete the last user input
    env_info = json.loads(response)
    # Define truth value mapping table
    truthy_values = {'true', '1', 'yes', 'on', 'y'}
    falsy_values = {'false', '0', 'no', 'off', 'n'}
    raw_value = str(env_info['is_plot']).lower()
    if raw_value in truthy_values:
        value = True
    elif raw_value in falsy_values:
        value = False
    # ipdb.set_trace()
    
    return value


def critic_judge(env_agent, now_dialogue, all_conversation, prompt_all, now_plot_turns, story, turns, left_plot_nodes, nodes_list=None, config=None):
    """Critic determines whether plot advancement is needed under current dialogue
    """
    # ipdb.set_trace()
    pre_nodes, now_nodes, next_nodes = nodes_list if nodes_list else ("None", "None", "None")
    now_dialogue = get_recent_dialogue(all_conversation, now_dialogue)
    min_d, max_d = get_min_max(config["require_turns"])
    critic = Template(prompt_all.zh_prompt["critic_v4"]).substitute(now_dialogue=now_dialogue,
                                                                                        pre_plot=pre_nodes,
                                                                                        now_plot=now_nodes,
                                                                                        next_plot=next_nodes,
                                                                                        now_plot_turns=now_plot_turns,
                                                                                        require_turns=config["require_turns"],
                                                                                        left_dialogue_length=config["require_turns"] - turns,
                                                                                        left_nodes=left_plot_nodes,
                                                                                        story=story,
                                                                                        turns=turns,
                                                                                        min_d=min_d,
                                                                                        max_d=max_d
                                                                                        )
    critic_prompt = [{"role": "user", "content": critic}]
    response = env_agent.chat(critic_prompt, judge_schema)
    response = extract_and_parse_json(response)
    env_agent.delete_last() # Delete the last user input
    env_info = json.loads(response)
    
    # ipdb.set_trace()
    
    return eval(env_info["is_plot"])



def get_final_end(env_agent, story, prompt_all, history, 
                      config=None, dialogue_summary=None, all_conversation=None, nodes_list=None):
    """Final ending, equivalent to the final plot also ending, give a stable big ending narration
    """
    now_nodes, next_nodes = nodes_list if nodes_list else ("None", "None", "None")
    recent_dialogue = get_recent_dialogue(all_conversation, history, True)
    end_content = Template(prompt_all.zh_prompt["end_note"]).substitute(story_line=story["plot_lines"],
                                                                                        now_dialogue=recent_dialogue,
                                                                                        all_turns=config["require_turns"] if config and "require_turns" in config else 40,
                                                                                        now_plot=now_nodes,
                                                                                        next_plot=next_nodes,
                                                                                        )
    end_prompt = [{"role": "user", "content": end_content}]
    response = env_agent.chat(end_prompt, end_schema)
    response = extract_and_parse_json(response)
    env_agent.delete_last() # Delete the last user input
    env_info = json.loads(response)
    
    return env_info


def simple_fix(response):
    """Simple JSON fix"""
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        # Try to extract basic fields with regex
        import re
        
        env_info = {}
        
        # Extract next_role
        role_match = re.search(r'"next_role":\s*"([^"]+)"', response)
        if role_match:
            env_info["next_role"] = role_match.group(1)
        
        # Extract narration (match until next " or })
        narration_match = re.search(r'"narration":\s*"(.*?)(?="\s*[},])', response, re.DOTALL)
        if narration_match:
            env_info["narration"] = narration_match.group(1)
        
        return env_info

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

def env_agent_process(now_agent, turns, env_agent, story, prompt_all, unspeaking_character, history, 
                      config=None, dialogue_summary=None, all_conversation=None, nodes_list=None):
    """Environment agent advances the story
    """
    now_nodes, next_nodes = nodes_list if nodes_list else ("None", "None", "None")
    recent_dialogue = get_recent_dialogue(all_conversation, history, True)
    recent_Narration = get_recent_Narration(all_conversation, history, True)
    dialogue_process_content = Template(prompt_all.zh_prompt["env_process_v9"]).substitute(now_agent_name=now_agent.name,
                                                                                         unspeaking_character=unspeaking_character,
                                                                                         turns=turns,
                                                                                        story_line=story["plot_lines"],
                                                                                        now_dialogue=recent_dialogue,
                                                                                        all_turns=config["require_turns"] if config and "require_turns" in config else 40,
                                                                                        now_plot=now_nodes,
                                                                                        recent_Narration=recent_Narration, 
                                                                                        next_plot=next_nodes,
                                                                                        )
    
    dialogue_prompt = [{"role": "user", "content": dialogue_process_content}]
    response = env_agent.chat(dialogue_prompt, env_process_schema)
    response = extract_and_parse_json(response)
    env_agent.delete_last() # Delete the last user input
    # ipdb.set_trace()
    env_info = json.loads(response)
    
    # ipdb.set_trace()
    return env_info


def update_agent_memory(now_agent, agent_set, now_agent_response, now_agent_reply_simple):
    """Update agent memory
    """
    # Agent can only know the other party's actions and statements
    for agent in agent_set:
        if agent.name == now_agent.name:
            now_agent_reply_distinct = [{"role": "assistant", "content": now_agent_response}]
        else:
            now_agent_reply_distinct = [{"role": "user", "content": f"{now_agent.name}:" + now_agent_reply_simple}]
        agent.update(now_agent_reply_distinct)

    return agent_set

def add_env_memory(turns, all_conversation, env_agent, prompt_all):
    """Update environment agent memory
    """
    env_summary_times = all_conversation.meta_data["plot_summary_turn"]
    up_to_now_dialogue = all_conversation.meta_data["role_dialogue"]["turns"][env_summary_times:turns-1]
    prompt = Template(prompt_all.zh_prompt["dialogue_summary"]).substitute(dialogue=up_to_now_dialogue)
    prompt = [{"role": "user", "content": prompt}]
    dialogue_summary = env_agent.chat(prompt)
    env_agent.delete_last() # Delete the last user input
    prompt = [{"role": "system", "content": dialogue_summary}]
    env_agent.update(prompt)

    return env_agent, all_conversation

def get_plots(now_plot_index, plot_nodes):
    """Get current plot node based on current plot point index
    """
    if now_plot_index - 1 < 0:
        pre_nodes = "None"
    else:
        pre_nodes = plot_nodes[now_plot_index - 1]
    if now_plot_index + 1 >= len(plot_nodes):
        next_nodes = "None"
    else:
        next_nodes = plot_nodes[now_plot_index + 1]
    now_nodes = plot_nodes[now_plot_index]

    return pre_nodes, now_nodes, next_nodes


def get_result_path(config, args):
    """Get result storage path
    """
    result_path_structure = {
        "output_path": config["output_path"] if config and "output_path" in config else args.output_path,
        "model": config["model"],
        "language": args.language,
        "require_turns": config["require_turns"] if config and "require_turns" in config else 40,
        "random_seed": config["random_seed"] if config and "random_seed" in config else 42,
        "mode": "user" if args.is_user else "agent",
    }
    if args.rely_gt:
        result_path_structure["mode"] += "_gt"
    result_path = (f'{result_path_structure["output_path"]}/'
               f'{result_path_structure["model"]}_'
               f'{result_path_structure["language"]}_'
               f'turns{result_path_structure["require_turns"]}_'
               f'{result_path_structure["mode"]}_'
               f'seed{result_path_structure["random_seed"]}.json')
    
    return result_path

def read_jsonl_to_list(file_path):
    """
    Read JSONL file and return list containing all JSON objects
    
    Args:
        file_path (str): JSONL file path
        
    Returns:
        list: List containing all JSON objects
    """
    data_list = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:  # Skip empty lines
                    try:
                        data = json.loads(line)
                        data_list.append(data)
                    except json.JSONDecodeError as e:
                        print(f"JSON parsing error (line content: {line}): {e}")
                        continue
    except FileNotFoundError:
        print(f"File does not exist: {file_path}")
    except Exception as e:
        print(f"Error reading file: {e}")
    
    return data_list

def main(select_pairs, persona_list, idx, file_id):
    """Main function, controls the entire dialogue process
    """
    # Create ArgumentParser object
    parser = argparse.ArgumentParser(description='Role-playing data generation')

    # Add optional parameters
    parser.add_argument('--config', '-c', help='Configuration file to use', default="play_en.yaml")
    parser.add_argument('--language', '-l', help='Language version of generated dataset', default="en")
    parser.add_argument('--output_path', help='Output data path', default='output')

    # Parse parameters
    args = parser.parse_args()
    
    prompt_all = PromptAll()
    config = read_yaml(args.config)
    random.seed(config["random_seed"])
    # persona_list, select_pairs = get_roles(config)
    set_random_seed(config['random_seed'])
    meta_data_all_list = []
    
    
    try:
        # Start each group of role dialogues
        print(f"🤖Processing group {idx+1} role dialogue...")
        agent_set = [LLM_generate(persona_list[i]["Name"], persona_list[i], config) for i in select_pairs[idx]] # Register role list
        role_profile_list = [item.profile for item in agent_set]
        all_conversation = DataColector()
        all_conversation.meta_data["dialogue_id"] = f"dialogue_{idx+1}"
        all_conversation.meta_data["characters"]["profiles"] = role_profile_list
        
        # Generate environment and story for these roles
        print("🤖Generating environment and story for these roles...")
        story_original, story, env_agent = env_construct_story(role_profile_list, prompt_all, config=config)
        all_conversation.meta_data["plot"]["scene"] = story["env"]
        all_conversation.meta_data["plot"]["topic"] = story["topic"]
        all_conversation.meta_data["plot"]["story_line"] = story["plot_lines"]
        plot_nodes = extract_plot_nodes(story["plot_lines"])
        left_plot_nodes = len(plot_nodes) - 1
        # ipdb.set_trace()

        # Register environment and role information into different agents, simultaneously initialize memory for different agents
        print("🤖Initializing role agents...")
        agent_set = character_agent_init([persona_list[i] for i in select_pairs[idx]], prompt_all, config=config)
        # ipdb.set_trace()

        # After initialization, start formal dialogue
        turns = 1
        dialogue_stop = False
        dialogue_summary = None
        now_plot_index = 0 # Current plot point progress
        pre_nodes, now_nodes, next_nodes = get_plots(now_plot_index, plot_nodes)
        plot_turns = 0
        critic_agent = LLM_generate("critic", profile='', config=config) # Environment agent
        while not dialogue_stop:
            is_turn_over = False
            print(f"🤖Current dialogue turn: {turns} ")
            now_turns_record = {
                "turn": turns,
                "dialogue_history": [],
                "plot": False
            }
            now_turns_record_narration = {
                "turn": turns,
                "narration_history": [],
                "plot": False
            }
            now_turns_record_pure = {
                "turn": turns,
                "dialogue_history": [],
                "plot": False
            }
            # First let environment agent designate the first speaking role, then start dialogue, store unspeaking roles, and specify who the current role is speaking to
            if turns == 1:
                unspeaking_character = [agent.name for agent in agent_set]
                env_info = env_agent_first_process(env_agent, story, prompt_all, unspeaking_character, config=config)
                now_turns_record["dialogue_history"].append(f"narration : {env_info['narration']}")
                print("Next speaker:", env_info["next_role"])
                print("narration:", env_info["narration"])
                # Environment agent designates first speaking role
                while not is_turn_over:
                    for agent in agent_set:
                        if agent.name == env_info["next_role"]:
                            now_agent = agent 
                            break
                    print(f"🤖Current agent: {now_agent.name}")
                    now_agent_response = agent_dialogue_func(now_agent, [{"role": "user", "content": env_info["narration"]}], prompt_all, config=config)
                    agent_set = update_agent_memory(now_agent, agent_set, now_agent_response, now_agent_response)
                    now_turns_record["dialogue_history"].append(f"{now_agent.name} : {now_agent_response}")
                    now_turns_record_pure["dialogue_history"].append(f"{now_agent.name} : {now_agent_response}")
                    # Update unspeaking role list
                    unspeaking_character = remove_role_comprehension(unspeaking_character, now_agent.name)
                    # Environment model determines next speaker from current role's speech
                    now_plot_turns = turns - plot_turns
                    is_plot = judge_plot(env_agent, now_turns_record["dialogue_history"], all_conversation, 
                                            prompt_all, now_plot_turns, nodes_list=(pre_nodes, now_nodes, next_nodes), config=config)
                    if is_plot:
                        # If advancing plot, need critic to judge whether to advance
                        critic_result = critic_judge(critic_agent, 
                                                        now_turns_record["dialogue_history"], 
                                                        all_conversation, 
                                                        prompt_all, 
                                                        now_plot_turns, 
                                                        story, 
                                                        turns, 
                                                        left_plot_nodes, 
                                                        nodes_list=(pre_nodes, now_nodes, next_nodes), 
                                                        config=config)
                        # ipdb.set_trace()
                        if not critic_result:
                            # Critic disagrees, do not proceed
                            print("Critic disagrees with plot advancement, plot continues to develop")
                            is_plot = False
                            now_nodes_plot, next_nodes_plot = now_nodes, 'None'
                        else:
                            print("Critic agrees with plot advancement, plot continues to develop")
                            # If plot advancement is determined, need to save current dialogue turn, where it reached, plot advanced
                            now_turns_record["plot"], now_turns_record_pure["plot"], now_turns_record_narration["plot"] = True, True, True
                            plot_turns = turns
                            now_nodes_plot, next_nodes_plot = now_nodes, next_nodes
                            now_plot_index += 1
                            left_plot_nodes -= 1
                            pre_nodes, now_nodes, next_nodes = get_plots(now_plot_index, plot_nodes)
                    else:
                        now_nodes_plot, next_nodes_plot = now_nodes, 'None'
                    # ipdb.set_trace()
                    env_info = env_agent_process(now_agent, 
                                                turns, 
                                                env_agent, 
                                                story, 
                                                prompt_all, 
                                                unspeaking_character, 
                                                now_turns_record["dialogue_history"], 
                                                config=config,
                                                dialogue_summary=None,
                                                nodes_list=(now_nodes_plot, next_nodes_plot),)
                    now_turns_record["dialogue_history"].append(f"narration : {env_info['narration']}")
                    now_turns_record_narration["narration_history"].append(f"narration : {env_info['narration']}")
                    if len(unspeaking_character) == 0:
                        print("🤖All roles have spoken, ending current turn.")
                        is_turn_over = True
                # ipdb.set_trace()
            else:
                unspeaking_character = [agent.name for agent in agent_set]
                # ipdb.set_trace()
                # When reaching third turn, first two turns have been completed, need to summarize first two turns, then update summary turn
                if turns % config["env_turn_gap"] == 0:
                    env_agent, all_conversation = add_env_memory(turns, all_conversation, env_agent, prompt_all) # If reaching certain turns, need to summarize
                    all_conversation.meta_data["plot_summary_turn"] = turns # Update summary turn to current
                # ipdb.set_trace()
                while not is_turn_over:
                    for agent in agent_set:
                        if agent.name == env_info["next_role"]:
                            now_agent = agent 
                            break
                    print(f"🤖Current agent: {now_agent.name}")
                    now_agent_response = agent_dialogue_func(now_agent, [{"role": "user", "content": env_info["narration"]}], prompt_all, config=config)
                    agent_set = update_agent_memory(now_agent, agent_set, now_agent_response, now_agent_response)
                    now_turns_record["dialogue_history"].append(f"{now_agent.name} : {now_agent_response}")
                    now_turns_record_pure["dialogue_history"].append(f"{now_agent.name} : {now_agent_response}")
                    # Update unspeaking role list
                    unspeaking_character = remove_role_comprehension(unspeaking_character, now_agent.name)
                    # Environment model determines next speaker from current role's speech
                    now_plot_turns = turns - plot_turns
                    is_plot = judge_plot(env_agent, now_turns_record["dialogue_history"], all_conversation, prompt_all, 
                                            now_plot_turns, nodes_list=(pre_nodes, now_nodes, next_nodes), config=config)
                    if is_plot:
                        critic_result = critic_judge(critic_agent, 
                                                        now_turns_record["dialogue_history"], 
                                                        all_conversation, 
                                                        prompt_all, 
                                                        now_plot_turns, 
                                                        story, 
                                                        turns, 
                                                        left_plot_nodes,
                                                        nodes_list=(pre_nodes, now_nodes, next_nodes), 
                                                        config=config)
                        # ipdb.set_trace()
                        if not critic_result:
                            print("Critic disagrees with plot advancement, plot continues to develop")
                            # Critic disagrees, do not proceed
                            is_plot = False
                            now_nodes_plot, next_nodes_plot = now_nodes, 'None'
                        else:
                            print("Critic agrees with plot advancement, plot continues to develop")
                            # If plot advancement is determined, need to save current dialogue turn, where it reached, plot advanced
                            now_turns_record["plot"], now_turns_record_pure["plot"], now_turns_record_narration["plot"] = True, True, True
                            plot_turns = turns
                            now_nodes_plot, next_nodes_plot = now_nodes, next_nodes
                            now_plot_index += 1
                            left_plot_nodes -= 1
                            if now_plot_index == len(plot_nodes):
                                # Reached final plot node, directly terminate dialogue
                                # ipdb.set_trace()
                                print("Plot performance completed, judging final plot ending, concluding story")
                                end_narration = get_final_end(
                                                env_agent, 
                                                story, 
                                                prompt_all, 
                                                now_turns_record["dialogue_history"], 
                                                config=config,
                                                dialogue_summary=None,
                                                nodes_list=(now_nodes_plot, next_nodes_plot),
                                                )
                                now_turns_record["dialogue_history"].append(f"narration : {end_narration['narration']}")
                                now_turns_record_narration["narration_history"].append(f"narration : {end_narration['narration']}")
                                is_turn_over = True
                                break
                            pre_nodes, now_nodes, next_nodes = get_plots(now_plot_index, plot_nodes)
                    else:
                        now_nodes_plot, next_nodes_plot = now_nodes, 'None'
                    env_info = env_agent_process(now_agent, 
                                                turns, 
                                                env_agent, 
                                                story, 
                                                prompt_all, 
                                                unspeaking_character, 
                                                now_turns_record["dialogue_history"], 
                                                config=config,
                                                dialogue_summary=None,
                                                nodes_list=(now_nodes_plot, next_nodes_plot),
                                                )
                    if next_nodes_plot == 'None':
                        now_turns_record["dialogue_history"].append(f"narration : {env_info['narration']}")
                        now_turns_record_narration["narration_history"].append(f"narration : {env_info['narration']}")
                    else:
                        now_turns_record["dialogue_history"].append(f"narration* : {env_info['narration']}")
                        now_turns_record_narration["narration_history"].append(f"narration* : {env_info['narration']}")
                    if len(unspeaking_character) == 0:
                        print("🤖All roles have spoken, ending current turn.")
                        is_turn_over = True
                    # If current turn is high, update role historical memory, update every 5 turns
                    if turns % config["role_turn_gap"] == 0:
                        for agent in agent_set:
                            agent.update_role_memory(prompt_all)
                # ipdb.set_trace()
            all_conversation.meta_data["role_dialogue"]["turns"].append(now_turns_record)
            all_conversation.meta_data["role_dialogue"]["pure_turns"].append(now_turns_record_pure)
            all_conversation.meta_data["role_dialogue"]["narrations"].append(now_turns_record_narration)
            turns += 1
            print("========================================")
                # If agent judges story ended or maximum turns exceeded limit, stop dialogue
            if turns > config["max_turns"]:
                print("🤖Reached maximum dialogue turns, ending current dialogue.")
                # meta_data_all_list.append(all_conversation.get_meta_data())
                dialogue_stop = True
            if now_plot_index == len(plot_nodes):
                # Reached final plot node, directly terminate dialogue
                print("🤖All story plots have been performed, ending dialogue.")
                # meta_data_all_list.append(all_conversation.get_meta_data())
                dialogue_stop = True

        result_path = get_result_path(config, args)
        # write_json_list_to_file(meta_data_all_list, result_path, indent=2, ensure_ascii=False)
        with open(f'output_00001_part{file_id+1}_profile_dialogue_require{config["require_turns"]}_new.jsonl', 'a', encoding='utf-8') as f:
                            f.write(json.dumps(all_conversation.meta_data, ensure_ascii=False) + '\n')
        print(f"All dialogues saved to {result_path} ! 😘")
    except:
        exc_type, exc_value, exc_tb = sys.exc_info()
        print(f"Error type: {exc_type.__name__}")
        print(f"Error message: {exc_value}")
        print(f"Error file: {exc_tb.tb_frame.f_code.co_filename}")
        print(f"Error line: {exc_tb.tb_lineno}")
        
        # Get complete stack trace
        tb_list = traceback.format_tb(exc_tb)
        print("Stack trace:")
        for line in tb_list:
            print(line)

if __name__ == "__main__":
    for i in range(10):
        persona_list = read_jsonl_to_list(f'/data/sampled_profiles/role{i+1}_profile.jsonl') # Role profile directory
        idx_list = list(range(0, len(persona_list)))
        pairs_num = 5  # Randomly select several pairs of roles for dialogue
        select_pairs = get_random_pairs(idx_list, pairs_num) # Randomly select several pairs
        with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
                # Submit all tasks
                future_to_person = {
                    executor.submit(main, select_pairs, persona_list, idx, i): idx 
                    for idx in range(len(select_pairs))
                }