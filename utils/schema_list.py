import json
# Define format for profile generation
json_schema = json.dumps(
    {
        "type": "object",
        "properties": {
            "name": {"type": "string", "pattern": "^[\\w]+$"},
            "gender": {"type": "string"},
            "occupation": {"type": "string"},
            "age": {"type": "string"},
            "appearance": {"type": "string"},
            "core_personality": {"type": "string"},
            "secondary_personality": {"type": "string"},
            "motivation_and_beliefs": {"type": "string"},
            "signature_details": {"type": "string"},
            "past_experience": {"type": "string"}
        },
        "required": ["name", "occupation", "age", "appearance", "core_personality", "secondary_personality", "motivation_and_beliefs", "signature_details", "gender", "past_experience"],
    }
)

story_generate_schema = json.dumps(
    {
        "type": "object",
        "properties": {
            "env": {"type": "string"},
            "topic": {"type": "string"},
            "plot_lines": {"type": "string"},
        },
        "required": ["env", "topic", "plot_lines"],
    }
)


# Schema for environment agent when executing story progression
story_process_schema = json.dumps(
    {
        "type": "object",
        "properties": {
            "system": {"type": "string"},
            "next_role": {"type": "string"},
            "next_role_action": {"type": "string"},
            "finished": {"type": "string"}
        },
        "required": ["system", "next_role", "next_role_action", "finished"],
    }
)

# Schema for environment agent when executing story progression
critic_process_schema = json.dumps(
    {
        "type": "object",
        "properties": {
            "system": {"type": "string"},
            "next_role": {"type": "string"},
            "next_role_action": {"type": "string"},
            "finished": {"type": "string"},
            "new_story_line": {"type": "string"},
        },
        "required": ["system", "next_role", "next_role_action", "finished", "new_story_line"],
    }
)

# Schema for environment's first story progression
env_first_process_schema = json.dumps(
    {
        "type": "object",
        "properties": {
            "next_role": {"type": "string"},
            "narration": {"type": "string"},
            "target_role": {"type": "string"},
        },
        "required": ["next_role", "narration", "target_role"],
    }
)

# Schema for environment story progression
env_process_schemas = json.dumps(
    {
        "type": "object",
        "properties": {
            "next_role": {"type": "string"},
            "narration": {"type": "string"},
            "is_plot": {"type": "string"},
        },
        "required": ["next_role", "narration", "is_plot"],
    }
)

# Schema for environment story progression
env_process_schema = json.dumps(
    {
        "type": "object",
        "properties": {
            "next_role": {"type": "string"},
            "narration": {"type": "string"},
        },
        "required": ["next_role", "narration"],
    }
)

# Final schema for environment story progression
end_schema = json.dumps(
    {
        "type": "object",
        "properties": {
            "narration": {"type": "string"},
        },
        "required": ["narration"],
    }
)

# Judge schema
judge_schema = json.dumps(
    {
        "type": "object",
        "properties": {
            "is_plot": {"type": "string"},
        },
        "required": ["is_plot"],
    }
)