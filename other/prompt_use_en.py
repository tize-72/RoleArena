class PromptAll(object):
    def __init__(self):
        self.zh_prompt = {
        # Define the prompt for generating profile
        "generate_prompt" : """
        You are a seasoned novelist, playwright, director, and character creator. You need to refine the character's overall information based on the given "one-sentence character".\n

        ==【One-Sentence Character】==\n
        $one_sentence_role\n

        ==【Character Information Explanation】==\n
        For this "one-sentence character", you need to complete the following information:\n
        1. Describe the character's name, appearance, occupation, and gender.\n
        2. Describe the character's **core personality**, which refers to the "Big Five Personality Traits" in psychology (extraversion, agreeableness, conscientiousness, emotional stability, openness).\n
        3. Using the **dual personality combination theory**, describe the character's personality. It should consist of opposites (such as bravery and cowardice, kindness and selfishness, high responsibility but hidden antisocial tendencies), reflecting the contradictions and depth of human nature.\n
        4. Describe the character's **motivation and beliefs**, for example, "willing to do anything for revenge but protect the weak".\n
        5. Describe the character's **distinctive details** (habits, small actions, such as "tearing paper when nervous").\n
        6. Describe the character's past experiences.\n
        
        ==【Requirements】==\n
        1. Strictly follow the specified JSON output format. The output format is: {"Name": "Character's name", "Appearance": "Describe the character's overall appearance", "Age": "Character's age", "Occupation": "Character's occupation", "Gender": "Male or Female", "Core Personality": "Big Five Personality Traits (Extraversion, Agreeableness, Conscientiousness, Emotional Stability, Openness), each trait described in a sentence with no more than 10 words.", "Dual Personality": "Description in a sentence of no more than 10 words", "Motivation and Beliefs": "Reflect the character's values", "Distinctive Details": "List specific details about the character's life that help shape their image", "Past Experiences": "Describe 1-2 significant past experiences of the character, highlighting their traits."}\n
        2. [Important] Ensure that all double quotes in the strings are properly escaped, especially when extracting from the text.\n
        """,

        # Agent initialization
        "agent_init" : """
        You are a role-playing agent, and you are currently playing a role.\n
        ==【Basic Character Information】==\n
        $role_profile\n

        ==【Other Character Information】==\n
        $other_role_info\n
        """,

        # Agent dialogue
        "agent_dialog_v6" : \
        """
        You are role-playing as $name. Do not use third-person for actions or dialogue.\n
        
        ==【Narration】==\n
        $narration\n

        ==[Dialogue Requirements]==\n
        - Use < > to describe thoughts, and ( ) to describe actions. You can insert actions into the dialogue, e.g., <Should I do this?> "Hello," (tosses hair, smiles) "What are you planning to do?" (tilts head and looks at him). Keep actions and language as concise as possible, and ensure the dialogue flows naturally.\n
        - All thoughts, actions, and responses must be faithful to the character's personality and traits.\n
        - Your responses should take into account the current dialogue history and the narration requirements.\n
        - Your responses should not be too long and should conform to natural dialogue flow.\n
        """,

        # Environment agent story and environment generation
        "env_agent_story_v9": \
        """
        ==【Number of Storylines Required】==
        - The number of storylines should be chosen between $min_d and $max_d.

        ==【Task Description】==\n
        - 1. You need to create a role-playing scene for these characters. The scene can be imaginative but must fit the characters.\n
        - 2. In this scene, create a complete story with a theme.\n
        - 3. Based on the story theme, provide the number of storylines in line with the [Number of Storylines Required].\n
        - 4. The story's plot lines should be separated by numbers, e.g., 1. Characters are talking 2. Strange sounds are heard around, and one character goes to investigate 3. Characters work together to solve a puzzle...\n
        - 5. The plot twists should be dramatic, intriguing, and have surprises and suspense.\n
        - 6. The scene you create should allow characters to be in the same space and complete the dialogue.\n
        - 7. This scene should be real-time, with the characters gradually completing the entire story over time.\n

        ==【Format Requirements】==
        Strictly follow the JSON output format below:
        {
          "env": "Description of the environment where the character is, vivid and specific, must fit the character",
          "topic": "Story theme",
          "plot_lines": "For the given story theme, provide the full story plotlines separated by numbers, e.g., 1. Characters are talking, 2. Strange sounds are heard, one character investigates, 3. Characters solve a puzzle, 4. Story reaches its resolution"
        }
        """,

        # Environment first story development prompt
        "env_first_process" : \
        """
        ==【Character Not Yet Speaking】==:
        $unspeaking_character

        ==【Story Plotline】==\n
        $story_line

        ==【Current Environment】==\n
        $env

        ==【Task Description】==\n
        - This is the beginning stage of the story. Please select one character who has not spoken to speak next. Also, specify who the character is speaking to.\n
        - Add some narration based on the selected character and current environment. The narration should flow naturally and fit the characters and the environment. You can describe changes in the environment, characters' states, etc.\n

        ==【Format Description】==\n
        1. Strictly follow the specified JSON format. Output format should be: {"next_role":"The full name of the next character to speak (do not abbreviate or use other forms)", "narration":"Add some narration content. It should flow naturally and fit the characters and environment. You can describe environmental or character changes.", "target_role":"The full name of the target character for dialogue"}\n
        """,

        # Environment middle plot progression
        "env_process_v9" : \
        """
        ==【Character Who Has Spoken】==\n
        $now_agent_name\n

        ==【Character Not Yet Speaking】==:\n
        $unspeaking_character\n

        ==【Recent Dialogue History of the Characters】==\n
        $now_dialoge\n
        
        ==【Recent Narration】==\n
        $recent_Narration
        
        ==【Current Story Node】==\n
        $now_plot
        
        ==【Next Story Node】==\n
        $next_plot

        ==【Task Description】==\n
        - Based on the character who has spoken and the character who has not yet spoken, select the next character to speak. If there are more than 2 characters, consider when the remaining characters should join the conversation.\n
        - Add narration that fits the current story node's background and takes into account the recent dialogue history.\n
        - The narration should not repeat the recent narration but should naturally transition to the next step of the plot.\n
        - If there is a next story node, add appropriate narration to move the plot forward; otherwise, focus on the current story node.\n
        
        ==【Format Description】==\n
        1. Strictly follow the specified JSON format. Output format should be: {"next_role":"The full name of the next character to speak", "narration":"Narration content"}\n
        """,
        
        # Judge whether to push the plot
        "judge_v4" : \
        """
        ==【Dialogue History】==\n
        $now_dialoge\n

        ==【Current Story Node】==\n
        $now_plot\n
        
        ==【Current Story Node Dialogue Turns】==\n
        $now_plot_turns\n
        
        ==【Next Story Node】==\n
        $next_plot\n
        
        ==【Concept Explanation】==\n
        1. Current story node dialogue turns: This represents the number of turns characters have completed in the current story node.\n
        
        ==【Task Description】==\n
        - Based on the dialogue history, after 3-5 dialogue turns in the current story node, you should consider advancing the story to the next node and output True.\n
        - If the number of turns in the current node is less than 3-5, do not rush the plot development.\n
        - If the current story node can be concluded, output True to advance the plot.\n
        - If the current dialogue turns are 6 or more, force the advancement to the next story node by outputting True.\n
        
        ==【Format Description】==\n
        1. Strictly follow the specified JSON format. Output format should be: {"is_plot":"Whether to agree to push the plot to the next story node, output True if agreed, False otherwise"}\n
        """,

        # Critic agent
        "critic_v4" : \
        """
        You are an excellent playwright and director. Now, based on the given information, you need to make a judgment.
        ==【Dialogue History】==\n
        $now_dialoge\n
          
        ==【Remaining Minimum Dialogue Turns】==\n
        $left_dialog_length\n
        
        ==【Remaining Story Node Length】==\n
        $left_nodes\n
        
        ==【Current Story Node】==\n
        $now_plot\n
        
        ==【Current Story Node Dialogue Turns】==\n
        $now_plot_turns
        
        ==【Next Story Node】==\n
        $next_plot\n
        
        ==【Concept Explanation】==\n
        1. Minimum total turns required: The minimum number of dialogue turns required for the entire story development.\n
        2. Current story node dialogue turns: The number of turns characters have completed in the current story node.\n
        
        ==【Task Description】==\n
        - Another playwright requires you to decide whether to push the plot to the next story node. Based on the remaining dialogue turns and story node lengths, make your decision.\n
        - If the remaining story node length × (3-5) is significantly smaller than the remaining minimum dialogue turns, reject the plot progression and output False.\n
        - If the remaining story node length × (3-5) is greater than or equal to the remaining minimum dialogue turns, output True to allow plot progression.\n
        - If the remaining dialogue turns are less than 0, the dialogue length has already met the minimum requirements, and you should agree to plot progression.\n
        - If you feel the current story node is fully complete, agree to move the plot forward.\n
        
        ==【Format Description】==\n
Strictly follow the specified JSON format. The output must be a valid JSON object containing ONLY the key "is_plot" with a boolean value.

CRITICAL REQUIREMENTS:
1. Output MUST be valid JSON that can be parsed by json.loads()
2. Only one key allowed: "is_plot"
3. The value MUST be a JSON boolean (lowercase true/false without quotes)
4. No additional text, formatting, or explanations

CORRECT EXAMPLES (use exactly these formats):
{"is_plot": true}
{"is_plot": false}

INCORRECT EXAMPLES (never use these):
{"is_plot": "true"}  # WRONG: string with quotes
{"is_plot": "false"} # WRONG: string with quotes  
{"is_plot": True}    # WRONG: uppercase T
{"is_plot": False}   # WRONG: uppercase F
{
  "is_plot": true    # WRONG: multi-line formatting
}
"is_plot": true      # WRONG: not valid JSON object

Remember: 
- Use lowercase true/false (no quotes around the boolean)
- Output must be on a single line
- No pretty-printing or indentation
        """,
        
        "critic_single" : \
        """
        You are an excellent playwright and director. Now, based on the given information, you need to make a judgment.
        ==【Dialogue History】==\n
        $now_dialoge\n
        
        ==【Minimum Total Turns Required】==\n
        $require_turns\n
        
        ==【Current Dialogue Turns】==\n
        $turns\n
        
        ==【Remaining Minimum Dialogue Turns】==\n
        $left_dialog_length\n
        
        ==【Storyline】==\n
        $story\n
        
        ==【Current Story Node】==\n
        $now_plot\n
        
        ==【Current Story Node Dialogue Turns】==\n
        $now_plot_turns
        
        ==【Next Story Node】==\n
        $next_plot\n
        
        ==【Remaining Story Node Length】==\n
        $left_nodes\n
        
        ==【Concept Explanation】==\n
        1. Minimum total turns required: The minimum number of dialogue turns required for the entire story.\n
        2. Current story node dialogue turns: The number of turns completed in the current story node.\n
        
        ==【Task Description】==\n
        - You need to decide whether to push the plot to the next story node based on the remaining dialogue turns and remaining story node length.\n
        - If the remaining story node length × (3-6) cannot support the remaining minimum dialogue turns, reject the plot progression and output False.\n
        - If the remaining dialogue turns are less than 0, agree to plot progression.\n
        - If you believe the current story node is already complete, push the plot forward.\n
        - If the current story node's dialogue turns exceed 6, you should agree to plot progression to avoid dragging out the scene.\n
        
        ==【Format Description】==\n
        1. Strictly follow the specified JSON format. Output format should be: {"is_plot":"Whether to agree to push the plot to the next story node, output True if agreed, False otherwise"}\n
        """,
        
        # End note
        "end_note" : \
        """
        ==【Recent Dialogue History】==\n
        $now_dialoge\n
        
        ==【Story Plotline】==\n
        Current story node: $now_plot \n
        Next story node: $next_plot \n
        Total story lines: $story_line

        ==【Task Description】==\n
        - This is the conclusion of the story. Based on the recent dialogue history, the overall storyline, and the current story node, write a natural and smooth ending narration.
        
        ==【Format Description】==\n
        1. Strictly follow the specified JSON format. Output format should be: {"narration":"Narration content"}\n
        """,

        # Dialog summary
        "dialog_summary" : \
        """
        Now I give you a list of dialogues, with turns representing the dialogue round number. Please summarize the dialogues into a natural paragraph, mentioning the rounds.\n
        Dialogue list: $dialog
        """
        }

        self.en_prompt = {}
