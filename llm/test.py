import os
import configparser
from openai import OpenAI


# 创建 ConfigParser 对象并读取配置文件
config = configparser.ConfigParser()
config.read('config.ini')

# 从 'dashscope' 部分获取配置
dashscope_config = config['dashscope']
api_key_from_config = dashscope_config.get('api_key')
base_url = dashscope_config.get('base_url')
model_from_config = dashscope_config.get('model')

# 读取 prompt 文件内容
with open('user.prompt', 'r', encoding='utf-8') as f:
    user_prompt_content = f.read()
with open('system.prompt', 'r', encoding='utf-8') as f:
    system_prompt_content = f.read()

# 优先从环境变量中获取 API Key，如果不存在则从配置文件中获取
api_key = os.getenv("DASHSCOPE_API_KEY", api_key_from_config)

client = OpenAI(
    api_key=api_key,
    base_url=base_url,
)

completion = client.chat.completions.create(
    model=model_from_config,
    messages=[
        {"role": "system", "content": system_prompt_content},
        {"role": "user", "content": user_prompt_content},
    ],

)
print(completion.model_dump_json())