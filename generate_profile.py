import time
import openai
import ipdb
import json
from utils.prompt_new import *
from utils.schema_list import *
from utils import *
from string import Template

# Used to generate profiles
class LLM_generate(object):
    
    def __init__(self):
        self.client = openai.Client(base_url=f"xxx", api_key="xxx")
        self.history = []
    
    def get_response(self, content):
        messages = self.history + [{"role": "user", "content": content}]

        response = self.client.chat.completions.create(
            model="qwen",
            messages=messages,
            temperature=0.6,
            max_tokens=8096,
            response_format={
            "type": "json_schema",
            "json_schema": {"name": "foo", "schema": json.loads(json_schema)},
            },
        )
        # Extract content
        answer = response.choices[0].message.content
        print(answer)
        return answer

def generate_persona():
    gen_llm = LLM_generate()
    persona_cn_list = read_jsonl_to_list("xxx.jsonl")
    persona_list = []
    for person in persona_cn_list:
        # ipdb.set_trace()
        des = person["persona"]
        prompt_text = Template(generate_prompt).substitute(one_sentence_role=des)
        response = gen_llm.get_response(prompt_text)
        persona_list.append(json.loads(response))
        # ipdb.set_trace()
    write_json_list_to_file(persona_list, 'xxx.json')



if __name__ == "__main__":
    generate_persona()